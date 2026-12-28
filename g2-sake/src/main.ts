import {
  OsEventTypeList as Ev, StartUpPageCreateResult, waitForEvenAppBridge,
  type EvenHubEvent, type TextContainerProperty,
} from '@evenrealities/even_hub_sdk';
import { act, initial, resume, view, type Action, type State, type View } from './core';

const KEY = 'sake-v1';
const END_ITEM = 1;
const NAMES = ['title', 'body', 'hint'] as const;

/** イベントの種類が省略されたものはクリック(値0)として扱う。 */
export function toAction(e: EvenHubEvent): Action | 'exit' | undefined {
  if (e.menuItemClickEvent) return e.menuItemClickEvent.itemID === END_ITEM ? 'end' : undefined;
  const x = e.textEvent ?? e.sysEvent;
  if (!x || e.sysEvent?.imuData) return;
  switch (x.eventType ?? Ev.CLICK_EVENT) {
    case Ev.CLICK_EVENT: return 'click';
    case Ev.SCROLL_TOP_EVENT: return 'up';
    case Ev.SCROLL_BOTTOM_EVENT: return 'down';
    case Ev.LONG_PRESS_EVENT: return 'undo';
    case Ev.DOUBLE_CLICK_EVENT: return 'exit';
  }
}

function page(v: View) {
  const box = (i: number, y: number, height: number, extra: Partial<TextContainerProperty>) => ({
    xPosition: 8, yPosition: y, width: 560, height, containerID: i + 1, containerName: NAMES[i],
    content: v[NAMES[i]], paddingLength: 8, isEventCapture: 0, ...extra,
  }) as TextContainerProperty;
  return {
    containerTotalNum: 3,
    textObject: [
      box(0, 8, 56, {}),
      box(1, 84, 112, { isEventCapture: 1, paddingLength: 16, borderWidth: v.alert ? 5 : 1, borderColor: v.alert ? 15 : 5, borderRadius: 8 }),
      box(2, 224, 56, { textColor: 2 }),
    ],
    menuObject: { menuItems: [{ itemID: END_ITEM, itemName: '今日は終わり' }] },
  };
}

async function main() {
  const status = document.getElementById('status')!;
  const bridge = await waitForEvenAppBridge();
  let state: State = initial();
  try {
    const raw = await bridge.getLocalStorage(KEY);
    if (raw) state = { ...state, ...JSON.parse(raw) };
  } catch (e) { console.warn('保存データを読めません', e); }
  state = resume(state, Date.now());

  let shown = view(state, Date.now());
  const made = await bridge.createStartUpPageContainer(page(shown) as any);
  if (made !== StartUpPageCreateResult.success) {
    status.textContent = `グラスに表示できません (${made})`;
    return;
  }
  status.textContent = 'グラスに表示中';

  // 送信は1本の列で順番に行い、連打しても表示が前後しないようにする
  let queue = Promise.resolve();
  const enqueue = (job: () => Promise<unknown>) => {
    queue = queue.then(job).then(() => {}, (e) => console.error('送信失敗', e));
  };
  const draw = () => enqueue(async () => {
    const next = view(state, Date.now());
    if (next.key !== shown.key) {
      if (!(await bridge.rebuildPageContainer(page(next) as any))) throw new Error('rebuild');
    } else {
      for (const [i, name] of NAMES.entries()) {
        if (next[name] === shown[name]) continue;
        const ok = await bridge.textContainerUpgrade({ containerID: i + 1, containerName: name, content: next[name] } as any);
        if (!ok) throw new Error(name);
      }
    }
    shown = next;
  });
  const save = () => {
    const json = JSON.stringify(state);
    enqueue(async () => { if (!(await bridge.setLocalStorage(KEY, json))) throw new Error('save'); });
  };

  bridge.onEvenHubEvent((e) => {
    const a = toAction(e);
    if (!a) return;
    if (a === 'exit') { void bridge.shutDownPageContainer(1); return; }
    const now = Date.now();
    const current = resume(state, now);
    // 振り返りへ切り替わった直後の1回は、画面を見せるだけにする
    state = current === state ? act(state, a, now) : current;
    save();
    draw();
  });
  setInterval(() => { state = resume(state, Date.now()); draw(); }, 15_000);
}

void main();
