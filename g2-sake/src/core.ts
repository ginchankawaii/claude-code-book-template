// 表示や端末に依存しないルール。時刻は常に引数で受け取る。
export const MIN = 60_000;
export const WAIT = 30 * MIN; // 次の1杯までの間隔。設計上の目安で、医学的に安全な間隔ではない
export const ASK_AFTER = 45 * MIN; // 記録が途切れたら「今飲んでる?」と聞く
export const SESSION_GAP = 6 * 60 * MIN; // 最後の操作からこれだけ空いたら前回の飲み会とみなす

export const grams = (ml: number, percent: number) => (ml * percent * 0.8) / 100;
export const DRINKS = [
  { name: 'ハイボール', g: grams(350, 7) },
  { name: 'ビール中', g: grams(500, 5) },
  { name: '日本酒1合', g: grams(180, 15) },
  { name: 'ワイン1杯', g: grams(120, 12) },
];
export const MEMORY = ['全部ある', '一部ない', 'ほとんどない'];

export type Drink = { t: number; kind: number };
export type Past = { t: number; count: number; g: number; memory: number };
export type State = {
  phase: 'setup' | 'drinking' | 'ended' | 'review';
  limit: number;
  kind: number;
  memory: number;
  drinks: Drink[];
  last: number;
  past: Past[];
};
export type Action = 'click' | 'up' | 'down' | 'undo' | 'end';

export const initial = (): State => ({
  phase: 'setup', limit: 3, kind: 0, memory: 0, drinks: [], last: 0, past: [],
});

export const totalG = (s: State) => s.drinks.reduce((a, d) => a + DRINKS[d.kind].g, 0);

/** 起動時と定期更新時に呼ぶ。時間が空いた飲み会は振り返りへ回す。 */
export function resume(s: State, now: number): State {
  if ((s.phase !== 'drinking' && s.phase !== 'ended') || now - s.last < SESSION_GAP) return s;
  return s.drinks.length ? { ...s, phase: 'review', memory: 0 } : { ...s, phase: 'setup' };
}

const cycle = (i: number, d: number, n: number) => (i + d + n) % n;

export function act(s: State, a: Action, now: number): State {
  const step = a === 'up' ? -1 : a === 'down' ? 1 : 0;
  switch (s.phase) {
    case 'setup':
      if (step) return { ...s, limit: Math.min(5, Math.max(1, s.limit - step)) };
      return a === 'click' ? { ...s, phase: 'drinking', drinks: [], kind: 0, last: now } : s;
    case 'drinking':
      if (step) return { ...s, kind: cycle(s.kind, step, DRINKS.length) };
      if (a === 'click') return { ...s, drinks: [...s.drinks, { t: now, kind: s.kind }], last: now };
      if (a === 'undo') return { ...s, drinks: s.drinks.slice(0, -1), last: now };
      return { ...s, phase: 'ended', last: now };
    case 'ended': // 終了後に飲んでしまった場合も、正直に記録へ戻れるようにする
      return a === 'click' ? { ...s, phase: 'drinking' } : s;
    case 'review':
      if (step) return { ...s, memory: cycle(s.memory, step, MEMORY.length) };
      if (a !== 'click') return s;
      return {
        ...s, phase: 'setup', drinks: [],
        past: [...s.past, { t: s.last, count: s.drinks.length, g: Math.round(totalG(s)), memory: s.memory }].slice(-50),
      };
  }
}

export type View = { key: string; title: string; body: string; hint: string; alert: boolean };

export function view(s: State, now: number): View {
  const n = s.drinks.length;
  if (s.phase === 'setup') {
    const p = s.past.at(-1);
    return {
      key: 'setup', alert: false, title: `今日の上限  ${s.limit}杯`,
      body: p ? `前回 ${p.count}杯 約${p.g}g\n記憶: ${MEMORY[p.memory]}` : '食べてから飲む\n一緒の人に上限を伝える',
      hint: '上下:変更  クリック:開始',
    };
  }
  if (s.phase === 'review') {
    return {
      key: 'review', alert: false, title: `前回 ${n}杯  約${Math.round(totalG(s))}g`,
      body: `記憶は?\n> ${MEMORY[s.memory]}`, hint: '上下:選ぶ  クリック:保存',
    };
  }
  if (s.phase === 'ended') {
    return {
      key: 'ended', alert: false, title: `今日は終わり  ${n}杯`,
      body: '水を飲んで帰る\n運転は絶対にしない', hint: 'クリック:記録に戻る',
    };
  }
  const title = `${n}杯 / 上限${s.limit}杯   約${Math.round(totalG(s))}g`;
  const hint = `クリック:${DRINKS[s.kind].name}+1  上下:酒  長押し:取消`;
  if (n >= s.limit) {
    return {
      key: 'stop', alert: true, title,
      body: n > s.limit ? `${n - s.limit}杯オーバー\n記憶が飛ぶ前に帰れ` : 'ここで終わり\n次は炭酸水を頼め',
      hint,
    };
  }
  let body = '1杯目はゆっくり\n先に食べる';
  if (n) {
    const since = now - s.drinks[n - 1].t;
    if (now - s.last >= ASK_AFTER) body = '今、飲んでる?\n飲んだ分をクリック';
    else if (since < WAIT) body = `次は水か炭酸水\n酒はあと${Math.ceil((WAIT - since) / MIN)}分待つ`;
    else body = `残り${s.limit - n}杯\n水は飲んだ?`;
  }
  return { key: 'drinking', alert: false, title, body, hint };
}
