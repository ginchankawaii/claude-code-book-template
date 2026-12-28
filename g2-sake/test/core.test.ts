import { expect, test } from 'vitest';
import { act, ASK_AFTER, DRINKS, initial, MIN, resume, SESSION_GAP, totalG, view, type Action, type State } from '../src/core';

const run = (s: State, as: Action[], t = 0) => as.reduce((x, a) => act(x, a, t), s);

test('純アルコール量', () => {
  expect(DRINKS[0].g).toBeCloseTo(19.6);
  expect(DRINKS[1].g).toBeCloseTo(20);
});
test('上限は1〜5杯で、開始後は変えられない', () => {
  expect(run(initial(), Array(9).fill('up')).limit).toBe(5);
  expect(run(initial(), Array(9).fill('down')).limit).toBe(1);
  expect(run(initial(), ['click', 'up', 'up']).limit).toBe(3);
});
test('3杯で停止、超過も数え、取消できる', () => {
  let s = run(initial(), ['click', 'click', 'click']);
  expect(view(s, 0).key).toBe('drinking');
  s = act(s, 'click', 0);
  expect(view(s, 0).key).toBe('stop');
  s = act(s, 'click', 0);
  expect(view(s, 0).body).toContain('1杯オーバー');
  expect(act(s, 'undo', 0).drinks).toHaveLength(3);
});
test('待ち時間と、押し忘れの確認', () => {
  const s = run(initial(), ['click', 'click']);
  expect(view(s, 10 * MIN).body).toContain('あと20分');
  expect(view(s, ASK_AFTER).body).toContain('今、飲んでる?');
});
test('翌日は振り返りになり、記録が残る', () => {
  let s = resume(run(initial(), ['click', 'click', 'click']), SESSION_GAP);
  expect(s.phase).toBe('review');
  s = run(s, ['down', 'click'], SESSION_GAP);
  expect(s.past[0]).toMatchObject({ count: 2, g: 39, memory: 1 });
  expect(s.phase).toBe('setup');
  expect(totalG(s)).toBe(0);
});
test('終了後も記録に戻れる', () => {
  const s = run(initial(), ['click', 'click', 'end']);
  expect(s.phase).toBe('ended');
  expect(act(s, 'click', 0)).toMatchObject({ phase: 'drinking', drinks: [{ kind: 0 }] });
});
