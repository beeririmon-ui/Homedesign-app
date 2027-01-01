from go import *
PL={c['id']:c for c in json.load(open(R+'assets/prompts/fb173-2027-01-01/med-mb0-plan.json'))['calls']};O=C71+'calls/med0/'
def run(n,base,take,box=None,extra='',ar='16:9',sub=()):
  c=PL['MB0-'+n];p=c['prompt']
  for x,y in sub: assert x in p,x;p=p.replace(x,y)
  return call0(n,[crop(S+base,box or c['crop']),O+f'MB0-{n}-board.jpg'],(p+' '+extra).strip(),take,ar)
