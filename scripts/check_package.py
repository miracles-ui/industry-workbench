#!/usr/bin/env python3
"""Check a shareable Skill's working-tree files. Reports locations, never matched values."""
import argparse
import json
import re
from pathlib import Path

PATTERNS = {
    'personal-machine-path': re.compile(r'/(?:Users|home)/[A-Za-z0-9_.-]+(?:/[^\s`\"\'<>]*)?'),
    'windows-user-path': re.compile(r'\b[A-Za-z]:\\(?:Users|Documents and Settings)\\[^\s\\\"\']+'),
    'private-network-url': re.compile(r'https?://(?:10(?:\.\d{1,3}){3}|192\.168(?:\.\d{1,3}){2}|172\.(?:1[6-9]|2\d|3[01])(?:\.\d{1,3}){2})(?::\d+)?'),
    'access-token': re.compile(r'\b(?:gh[pousr]_|github_pat_|sk-(?:proj-)?)[A-Za-z0-9_-]{20,}'),
    'bearer-value': re.compile(r'\bBearer[ \t]+[A-Za-z0-9._~+/=-]{12,}'),
    'secret-assignment': re.compile(r'''(?i)(?:api[_-]?key|access[_-]?token|client[_-]?secret|password)\s*[:=]\s*['\"]([^'\"\s]{12,})['\"]'''),
    'personal-cloud-link': re.compile(r'https?://(?:www\.)?(?:kdocs\.cn/l|comate\.wpsgo\.com/s|o\.wpsgo\.com/app)/[A-Za-z0-9/_-]{6,}'),
    'identity-number-candidate': re.compile(r'(?<!\d)\d{17}[\dXx](?!\d)'),
    'phone-number-candidate': re.compile(r'(?<!\d)1[3-9]\d{9}(?!\d)'),
    'private-key-block': re.compile(r'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----'),
}
EMAIL = re.compile(r'\b[A-Za-z0-9._%+-]+@([A-Za-z0-9.-]+\.[A-Za-z]{2,})\b')
RESERVED_DOMAINS = {'example.com','example.org','example.net','example.invalid'}
def safe_location(relative, private_terms):
    if any(term.casefold() in relative.casefold() for term in private_terms if term):return '<sensitive-path>'
    if any(pattern.search(relative) for pattern in PATTERNS.values()):return '<sensitive-path>'
    return relative

def inspect_text(relative, text, private_terms=()):
    findings=[]
    sensitive_name=any(term.casefold() in relative.casefold() for term in private_terms if term)
    shown=safe_location(relative,private_terms)
    if sensitive_name:findings.append({'file':shown,'line':0,'kind':'private-filename'})
    for number,line in enumerate(text.splitlines(),1):
        for kind,pattern in PATTERNS.items():
            if pattern.search(line):findings.append({'file':shown,'line':number,'kind':kind})
        for match in EMAIL.finditer(line):
            domain=match.group(1).lower()
            if domain not in RESERVED_DOMAINS and not domain.endswith(('.invalid','.test')):
                findings.append({'file':shown,'line':number,'kind':'email-candidate'})
        if any(term.casefold() in line.casefold() for term in private_terms if term):
            findings.append({'file':shown,'line':number,'kind':'private-term'})
    return findings

def check_root(root, private_terms=()):
    root=Path(root).resolve();findings=[]
    manifest=root/'release-files.json'
    if not manifest.is_file():return [{'file':'release-files.json','line':0,'kind':'missing-whitelist'}]
    try:
        spec=json.loads(manifest.read_text(encoding='utf-8'));allowed=spec['files']
        if not isinstance(allowed,list) or not allowed or len(allowed)!=len(set(allowed)):raise ValueError()
        if not all(isinstance(s,str) and s and not Path(s).is_absolute() and '..' not in Path(s).parts for s in allowed):raise ValueError()
    except (ValueError,KeyError,TypeError):return [{'file':'release-files.json','line':0,'kind':'invalid-whitelist'}]
    actual=set()
    for p in sorted(root.rglob('*')):
        rel=p.relative_to(root).as_posix()
        shown=safe_location(rel,private_terms)
        if '.git' in p.relative_to(root).parts:continue
        if p.is_symlink():
            findings.append({'file':shown,'line':0,'kind':'symlink-not-allowed'});continue
        if not p.is_file():continue
        actual.add(rel)
        if rel not in allowed:
            findings.append({'file':'<unlisted-file>','line':0,'kind':'file-outside-whitelist'});continue
        if p.stat().st_size>1_000_000:
            findings.append({'file':shown,'line':0,'kind':'oversized-file-unreviewed'});continue
        try:text=p.read_text(encoding='utf-8')
        except (UnicodeError,OSError):
            findings.append({'file':shown,'line':0,'kind':'unreadable-or-nontext-file'});continue
        findings.extend(inspect_text(rel,text,private_terms))
    for missing in sorted(set(allowed)-actual):findings.append({'file':safe_location(missing,private_terms),'line':0,'kind':'missing-whitelisted-file'})
    return findings

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('root',type=Path);parser.add_argument('--private-terms-file',type=Path)
    args=parser.parse_args();terms=[]
    if args.private_terms_file:
        p=args.private_terms_file.resolve()
        if p.is_relative_to(args.root.resolve()):parser.error('private terms must remain outside the shareable directory')
        try:terms=[x.strip() for x in p.read_text(encoding='utf-8').splitlines() if x.strip()]
        except (OSError,UnicodeError):parser.error('private terms file cannot be read; scan blocked')
    try:findings=check_root(args.root,terms)
    except OSError:findings=[{'file':'<unreadable>','line':0,'kind':'filesystem-scan-failed'}]
    print(json.dumps({'passed':not findings,'findings':findings,'privateTermsUsed':bool(terms),'scope':'working-tree text files and whitelist; Git history and semantic privacy require separate review'},ensure_ascii=False,indent=2))
    return 1 if findings else 0

if __name__=='__main__':raise SystemExit(main())
