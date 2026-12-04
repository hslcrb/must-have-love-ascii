type Element = { html: string };
declare global {
  namespace JSX {
    interface IntrinsicElements { [tag: string]: Record<string, string> }
  }
}
const escape = (s: string): string => s.replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]!));
const tags = new Set(['main','nav','article','section','h1','h2','p','ul','li','a']);
export function h(tag: string, props: Record<string,string> | null, ...children: (Element|string)[]): Element {
  if (!tags.has(tag)) throw new Error('invalid tag');
  const attrs = Object.entries(props || {}).map(([k,v]) => {
    if (!['id','lang','href','aria-label'].includes(k)) throw new Error('invalid attribute');
    if (k === 'href' && !/^(#[a-z]+|https:\/\/github\.com\/hslcrb\/must-have-love-ascii\/[A-Za-z0-9./_-]+)$/.test(v)) throw new Error('invalid href');
    return ` ${k}="${escape(v)}"`;
  }).join('');
  return {html:`<${tag}${attrs}>${children.map(c => typeof c === 'string' ? escape(c) : c.html).join('')}</${tag}>`};
}
export function page(title: string, body: Element, digest: string): string {
  return `<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="source-sha256" content="${escape(digest)}"><title>${escape(title)}</title><style>:root{color-scheme:dark}body{margin:0;background:#0f0f0f;color:#ececec;font:1rem/1.75 system-ui,sans-serif}main{max-width:68ch;margin:auto;padding:clamp(1rem,4vw,3rem)}nav{display:flex;flex-wrap:wrap;gap:1rem}article,section{border-top:1px solid #595959;padding-block:1.5rem}h1,h2{line-height:1.3;color:#ffe0a1}a{color:#ffe0a1;overflow-wrap:anywhere}a:focus-visible{outline:3px solid white;outline-offset:4px}p{overflow-wrap:anywhere}</style></head><body>${body.html}</body></html>`;
}
