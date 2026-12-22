"""Prepare the prospectively specified gene-disjoint 50-case cohort."""

import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re

from variant_trace.paths import ROOT
from variant_trace.reports.cases import load_records
from variant_trace.sources.clinvar import extract, write_json, digest
from variant_trace.datasets.separate import coordinates

DATA = ROOT / "cases/fifty-v1.1"
EVAL = ROOT / "evaluations/fifty-v1.1"
GENES = set("ACADM ACADVL ACTC1 ALDH7A1 ALPL AR ARSA BCKDHA BCKDHB BTD CACNA1A CACNA1C CALM1 CDH1 CDKL5 COL1A1 COL1A2 COL3A1 CRYAB CYP21A2 DMD DSC2 DSG2 DSP ENG F8 F9 FAH FGFR2 FGFR3 FLCN GAA GALT GBA GLA GLDC HBA1 HBA2 HCN4 HEXA HFE HNF1A IDS IDUA JUP KCNJ2 LAMP2 LMNA MEN1 MTM1 MUTYH MYBPC3 NEXN NF1 NF2 OTC PHEX PKD1 PKD2 PKP2 PLN PLOD1 PTCH1 RB1 RYR2 SCN1A SCN2A SCN1B SCN4B SMN1 SOD1 STK11 TNNC1 TNNI3 TNNT2 TSC1 USH2A VHL WFS1 WT1".split())
STRATA = [("reasoned_change",7),("concordant_narrative",10),("unexplained_change",13),
          ("stable_pathogenic",5),("stable_other",5),("same_direction_conflict",5),("scope_correction",5)]
PATHOGENIC = {"pathogenic","likely pathogenic","pathogenic/likely pathogenic"}
BENIGN = {"benign","likely benign","benign/likely benign"}
ASSERTED = PATHOGENIC | BENIGN | {"uncertain significance"}


def label(value): return value.strip().lower()


def direction(value):
    value=label(value)
    return "pathogenic" if value in PATHOGENIC else "benign" if value in BENIGN else "uncertain" if value=="uncertain significance" else None


def narrative(scv):
    return " ".join(t for field in ["comments","descriptions"] for t in scv[field] if t.strip().lower() not in ["not provided","not specified"])


def qualifying(scv):
    text=narrative(scv)
    return len(text)>=120 and bool(re.search(r"segregat|famil|affected|patient|functional|experiment|\brna\b|splic|\bcases?\b",text,re.I))


def category(a,b):
    old,new=label(a['classification']),label(b['classification'])
    before={s['accession']:s for s in a['submissions']}
    changed=[s for s in b['submissions'] if s['accession'] not in before or narrative(s)!=narrative(before[s['accession']])]
    qualified=any(qualifying(s) for s in changed)
    if old!=new and old in ASSERTED and new in ASSERTED:
        return 'reasoned_change' if qualified else 'unexplained_change'
    if old==new and old in ASSERTED and any(s['accession'] not in before and qualifying(s)
            and direction(s['classification'])==direction(old) for s in b['submissions']):
        return 'concordant_narrative'
    def substantive(r):
        return sorted((s['accession'],label(s['classification']),tuple(s['comments']),tuple(s['descriptions']),tuple(sorted(s['pmids']))) for s in r['submissions'])
    if old==new and old in ASSERTED and substantive(a)==substantive(b) and set(a['variant_pmids'])==set(b['variant_pmids']):
        return 'stable_pathogenic' if old in PATHOGENIC else 'stable_other'
    if 'conflict' in new and 'conflict' not in old and b['submissions'] and not qualified:
        directions={direction(s['classification']) for s in b['submissions']}
        if directions in [{'pathogenic'},{'benign'}]: return 'same_direction_conflict'
    if old in ASSERTED and new=='not provided' and any(s['accession'] in before and 'literature report' in narrative(s).lower()
            and 'does not necessarily reflect' in narrative(s).lower() for s in b['submissions']):
        return 'scope_correction'


def exclusions():
    genes={'BRCA1','BRCA2','CFTR','LDLR','MYH7','SCN5A'};variants=set();accessions=set()
    for name in ['public-five','separate-twenty']:
        for r in load_records(ROOT/'cases'/name/'2016.jsonl').values():
            genes.update(r['genes']);variants.add(r['variation_id']);accessions.add(r['rcv_accession'])
    return genes,variants,accessions


def select(old,new):
    excluded_genes,excluded_variants,excluded_accessions=exclusions()
    pool=[];rejected=Counter()
    for acc in sorted(old.keys() & new.keys()):
        a,b=old[acc],new[acc]
        if acc in excluded_accessions or b['variation_id'] in excluded_variants or set(a['genes']+b['genes']) & excluded_genes:
            rejected['prior_development']+=1;continue
        if len(b['genes'])!=1 or any(a[k]!=b[k] for k in ['variation_id','allele_id','condition_id']) or not coordinates(a)&coordinates(b):
            rejected['identity_or_gene_ambiguity']+=1;continue
        origins={o.lower() for r in [a,b] for s in r['submissions'] for o in s['origins']}
        if 'germline' not in origins or any('somatic' in o for o in origins):rejected['origins']+=1;continue
        group=category(a,b)
        if group:pool.append({'rcv_accession':acc,'variation_id':b['variation_id'],'gene':b['genes'][0],
            'stratum':group,'rank':hashlib.sha256(f'variant-trace-fifty-v1.1:{acc}'.encode()).hexdigest()})
    picked=[];genes=Counter();variants=set()
    for group,quota in STRATA:
        found=[]
        for row in sorted((r for r in pool if r['stratum']==group),key=lambda r:r['rank']):
            if genes[row['gene']]>=3 or row['variation_id'] in variants:continue
            found.append(row);genes[row['gene']]+=1;variants.add(row['variation_id'])
            if len(found)==quota:break
        if len(found)!=quota:raise ValueError(f"cannot meet prespecified quota {group}: {len(found)}/{quota}; pool={dict(Counter(r['stratum'] for r in pool))}")
        picked.extend(found)
    return picked,{'pool_counts':dict(Counter(r['stratum'] for r in pool)),'rejected':dict(rejected),'selected_genes':dict(genes)}


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--candidates',action='store_true');args=parser.parse_args()
    cache=ROOT/'data/fifty-v1.1';cache.mkdir(exist_ok=True)
    if args.candidates:
        for year in ['2016','2017']:
            path=cache/f'{year}-candidates.jsonl'
            if path.exists():continue
            manifest=extract(ROOT/f'data/raw/ClinVarFullRelease_{year}-01.xml.gz',path,genes=GENES)
            write_json(cache/f'{year}-candidates.manifest.json',manifest)
            print(f'{year}: {manifest["counts"]["accepted"]} candidates',flush=True)
        return
    if (DATA/'selection.json').exists():raise ValueError('selection already exists; refusing replacement')
    old,new=(load_records(cache/f'{year}-candidates.jsonl') for year in ['2016','2017'])
    selected,audit=select(old,new);DATA.mkdir(exist_ok=True)
    write_json(DATA/'selection.json',{'selected_at':datetime.now(timezone.utc).isoformat(),'protocol_sha256':digest(EVAL/'PROTOCOL.md'),
        'inference_used_for_selection':False,'cases':selected,**audit})
    wanted={r['rcv_accession'] for r in selected}
    for year in ['2016','2017']:
        manifest=extract(ROOT/f'data/raw/ClinVarFullRelease_{year}-01.xml.gz',DATA/f'{year}.jsonl',accessions=wanted,xml_directory=DATA/'source_records'/year)
        write_json(DATA/f'{year}.manifest.json',manifest);print(f'Extracted {year}: {manifest["counts"]["accepted"]}',flush=True)
    write_json(DATA/'sources.json',json.loads((ROOT/'cases/separate-twenty/sources.json').read_text()))
    print('Selected 50 cases across',len(audit['selected_genes']),'genes',flush=True)


if __name__=='__main__':main()
