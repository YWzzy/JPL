// 取一个文件；线上偶发失败时隔一秒再试一次
export async function get(f, base) {
  const once = async () => { const r = await fetch(new URL(f, base)); if (!r.ok) throw new Error(`资源 ${f}：HTTP ${r.status}`); return r; };
  try { return await once(); } catch { await new Promise(r => setTimeout(r, 1000)); return once(); }
}

// 取二进制资产。files 是一个文件名，或同一份数据按顺序拆成的几段（发布包会压缩、改名、拆段，见 ../pack_release.py；本机开发用的是原样文件）。
// 每段单独看文件头：是 gzip 就解开，不是就原样用，所以中途的服务器自己解过压也不受影响。
const open = async (f, base) => {
  const b = await (await get(f, base)).blob(), head = new Uint8Array(await b.slice(0, 2).arrayBuffer());
  return head[0] === 0x1f && head[1] === 0x8b ? new Response(b.stream().pipeThrough(new DecompressionStream('gzip'))).blob() : b;
};
export const fetchBin = async (files, base) => new Blob(await Promise.all([files].flat().map(f => open(f, base)))).arrayBuffer();
