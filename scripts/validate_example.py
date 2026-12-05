#!/usr/bin/env python3
"""Validate the deliberately fictional six-table example; never marks legal sources verified."""
import argparse
import json
from pathlib import Path
from urllib.parse import urlparse

TABLES=('policies','news','terms','sources','experiences','cases')

def validate(data):
    if not isinstance(data,dict) or data.get('schemaVersion')!=1:raise ValueError('unsupported schema')
    if data.get('fictional') is not True:raise ValueError('example must be explicitly fictional')
    modules=data.get('modules')
    if not isinstance(modules,list) or not modules:raise ValueError('modules missing')
    module_ids=[m.get('id') for m in modules if isinstance(m,dict)]
    if len(module_ids)!=len(modules) or not all(isinstance(x,str) and x for x in module_ids) or len(set(module_ids))!=len(module_ids):raise ValueError('invalid module IDs')
    ids=set();references=[];count=0
    tables = (*TABLES, 'practices') if 'practices' in data else TABLES
    for table in tables:
        if not isinstance(data.get(table),list) or (table in TABLES and not data[table]):raise ValueError('all six example tables must be present')
        for r in data[table]:
            if not isinstance(r,dict):raise ValueError('record is not an object')
            if table == 'practices':
                for field in ('stage', 'scene', 'pitfall'):
                    if not isinstance(r.get(field), str) or not r[field].strip():
                        raise ValueError('practice note needs stage, scene and pitfall')
                points = r.get('points')
                if not isinstance(points, list) or not points or not all(isinstance(p, str) and p.strip() for p in points):
                    raise ValueError('practice note needs nonempty steps')
            for key in ('id','title','category'):
                if not isinstance(r.get(key),str) or not r[key].strip():raise ValueError('required text missing')
            if r['id'] in ids:raise ValueError('duplicate record ID')
            ids.add(r['id']);count+=1
            if r.get('fictional') is not True:raise ValueError('all records must be fictional')
            for key in ('dimensions','modules'):
                if not isinstance(r.get(key),list) or not r[key] or not all(isinstance(v,str) and v.strip() for v in r[key]):raise ValueError('dimensions and modules must be nonempty arrays')
            if any('/' in x or '、' in x for x in r['dimensions']):raise ValueError('composite dimensions must be split')
            if not set(r['modules']).issubset(module_ids):raise ValueError('unknown module')
            if r.get('confidentiality')!='public':raise ValueError('shared example must be public')
            if not isinstance(r.get('summary'),str):raise ValueError('summary missing')
            verification=r.get('verification')
            if not isinstance(verification,dict) or verification.get('state')!='demo' or verification.get('checkedAt'):raise ValueError('fictional data must not claim verification')
            if r.get('sourceUrl'):
                url=urlparse(r['sourceUrl'])
                if url.scheme not in ('http','https') or not (url.hostname or '').endswith('.invalid'):raise ValueError('example URL must use reserved invalid domain')
            refs=r.get('relatedIds',[])
            if not isinstance(refs,list) or not all(isinstance(x,str) for x in refs):raise ValueError('invalid reference list')
            references.extend(refs)
    if not set(references).issubset(ids):raise ValueError('broken record reference')
    return {table:len(data[table]) for table in tables},count

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('example',type=Path);args=parser.parse_args()
    try:counts,total=validate(json.loads(args.example.read_text(encoding='utf-8')))
    except OSError:
        print(json.dumps({'passed':False,'error':'example cannot be read'},ensure_ascii=False));return 1
    except (ValueError,TypeError) as e:
        print(json.dumps({'passed':False,'error':str(e)},ensure_ascii=False));return 1
    print(json.dumps({'passed':True,'counts':counts,'total':total,'scope':'fictional example structure only'},ensure_ascii=False));return 0

if __name__=='__main__':raise SystemExit(main())
