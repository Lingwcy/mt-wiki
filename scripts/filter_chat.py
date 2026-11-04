#!/usr/bin/env python3
"""Filter extracted chat JSONL into a reviewable staging directory.

Each input line is [date, time, world, icons, player, delimiter, message].
Output contains wiki/ and quarantine/ directories plus report.json. The output
directory must not already exist. Original server logs are never modified.
"""
import argparse
import collections
import datetime
import json
import os
import re
import unicodedata
from pathlib import Path

DAY_MIN_MESSAGES=200
WINDOW_SECONDS=600
WINDOW_MIN_MESSAGES=100
MINUTE_MIN_MESSAGES=10
CONTEXT_SECONDS=600

# Political references previously identified as sensitive and clear privacy
# indicators are checked independently of traffic volume.
RESTRICTED=re.compile(r'习近平|毛泽东|共产党|共匪|国民党|中共|六四|天安门|法轮|台独|疆独|藏独|实名爆破|人肉搜索|社工库|未成年色情|恐怖袭击',re.I)
ID_NUMBER=re.compile(r'(?<!\d)\d{17}[\dXx](?!\d)')
MOBILE=re.compile(r'(?<!\d)1[3-9]\d{9}(?!\d)')
EMAIL=re.compile(r'(?i)(?<![\w.+-])[\w.+-]+@[a-z0-9.-]+\.[a-z]{2,}')
CONTACT=re.compile(r'(?:QQ|微信|电话|手机|身份证|户口|住址|姓名|个人信息)\s*(?:号码?|号|是|为|[:：])?\s*[\d零〇一二三四五六七八九幺]{5,}',re.I)

def second(t):
 return int(t[:2])*3600+int(t[3:5])*60+int(t[6:8])

def spam_intervals(records):
 grouped=collections.defaultdict(list)
 for d,t,w,icon,n,sep,msg in records:grouped[d,n].append(second(t))
 result={}
 for key,seq in grouped.items():
  if len(seq)<DAY_MIN_MESSAGES:continue
  seq.sort()
  if max(collections.Counter(v//60 for v in seq).values())<MINUTE_MIN_MESSAGES:continue
  ranges=[];j=0
  for i,t in enumerate(seq):
   while j<len(seq) and seq[j]<t+WINDOW_SECONDS:j+=1
   if j-i<WINDOW_MIN_MESSAGES:continue
   left=max(0,t-CONTEXT_SECONDS)
   right=min(86399,t+WINDOW_SECONDS-1+CONTEXT_SECONDS)
   if ranges and left<=ranges[-1][1]+1:ranges[-1]=(ranges[-1][0],max(ranges[-1][1],right))
   else:ranges.append((left,right))
  if ranges:result[key]=ranges
 return result

def content_reason(msg):
 text=unicodedata.normalize('NFKC',msg)
 if '大哥大嫂过年好' in text and '我是你爹你是我儿' in text:return '已识别隐私泄露刷屏模板'
 if RESTRICTED.search(text):return '敏感内容'
 if ID_NUMBER.search(text) or MOBILE.search(text) or EMAIL.search(text) or CONTACT.search(text):return '疑似个人信息'
 if any(ord(c)<32 for c in text) or any(c in '\u202a\u202b\u202c\u202d\u202e\u2066\u2067\u2068\u2069' for c in text):return '特殊控制字符'
 return None

def message(row):
 d,t,w,icons,name,delimiter,msg=row
 return f'[{t}] [{w}]'+(' ' if '⏱' in w else '')+f'{icons}{name}{delimiter} {msg}'

def safe_line(text):
 return ''.join(c if ord(c)>=32 and ord(c)!=127 and c not in '\u202a\u202b\u202c\u202d\u202e\u2066\u2067\u2068\u2069' else '\\u%04x'%ord(c) for c in text)

def main():
 ap=argparse.ArgumentParser(description=__doc__)
 ap.add_argument('--input',type=Path,required=True)
 ap.add_argument('--output',type=Path,required=True)
 args=ap.parse_args()
 rows=[json.loads(line) for line in args.input.open(encoding='utf8')]
 intervals=spam_intervals(rows)
 good=collections.defaultdict(list);bad=collections.defaultdict(list);reasons=collections.Counter()
 for row in rows:
  d,t,w,icons,name,delimiter,msg=row
  ts=second(t)
  reason=('同账号集中刷屏' if any(a<=ts<=b for a,b in intervals.get((d,name),[])) else content_reason(msg))
  if reason:bad[d].append((reason,message(row)));reasons[reason]+=1
  else:good[d].append(message(row))
 os.umask(0o077)
 args.output.mkdir(mode=0o700,parents=False,exist_ok=False)
 wiki=args.output/'wiki';quarantine=args.output/'quarantine'
 wiki.mkdir(mode=0o700);quarantine.mkdir(mode=0o700)
 stamp=datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds')
 for d,records in sorted(good.items()):
  longest=max([len(m.group()) for line in records for m in re.finditer(chr(96)+'+',line)] or [0])
  fence=chr(96)*max(3,longest+1)
  body=f'# 聊天记录导出\n\n- 源日志文件: {d}-*.log.gz\n- 导出时间: {stamp}\n- 记录数量: {len(records)}\n'
  body+='- 说明: 已按同账号集中刷屏及明确敏感内容规则筛选；未收录的记录保存在本地待审核目录。\n\n'
  (wiki/(d+'.md')).write_text(body+fence+'text\n'+'\n'.join(records)+'\n'+fence+'\n',encoding='utf8')
 for d,records in sorted(bad.items()):
  with (quarantine/(d+'.txt')).open('w',encoding='utf8') as f:
   for reason,line in records:f.write(f'[{reason}] {safe_line(line)}\n')
 report={'input_rows':len(rows),'retained':sum(map(len,good.values())),'quarantined':dict(reasons),'days':len(good),'quarantine_days':len(bad),
         'rules':{'day_min_messages':DAY_MIN_MESSAGES,'window_seconds':WINDOW_SECONDS,'window_min_messages':WINDOW_MIN_MESSAGES,'minute_min_messages':MINUTE_MIN_MESSAGES,'context_seconds':CONTEXT_SECONDS},
         'bursts':[{'date':d,'account':n,'intervals':ranges} for (d,n),ranges in sorted(intervals.items())]}
 (args.output/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
 print(json.dumps(report,ensure_ascii=False))
if __name__=='__main__':main()
