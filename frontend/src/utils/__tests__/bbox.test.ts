import { describe, expect, it } from 'vitest';
import { mapBboxToDisplay } from '../bbox';

describe('mapBboxToDisplay', () => {
  it('масштабирует координаты без смещения при совпадении пропорций', () => {
    const rect = mapBboxToDisplay(
      [100, 50, 300, 250],
      { width: 1000, height: 500 },
      { width: 500, height: 250 },
    );
    expect(rect).toEqual({ left: 50, top: 25, width: 100, height: 100 });
  });

  it('учитывает горизонтальный letterbox для портретного изображения', () => {
    // natural: 500x1000 (1:2), container: 800x500 -> scale = 0.5, rendered = 250x500, offsetX = 275
    const rect = mapBboxToDisplay(
      [100, 200, 300, 600],
      { width: 500, height: 1000 },
      { width: 800, height: 500 },
    );
    expect(rect).toEqual({ left: 325, top: 100, width: 100, height: 200 });
  });

  it('учитывает вертикальный letterbox для ландшафтного изображения', () => {
    // natural: 1000x500 (2:1), container: 500x500 -> scale = 0.5, rendered = 500x250, offsetY = 125
    const rect = mapBboxToDisplay(
      [100, 100, 500, 300],
      { width: 1000, height: 500 },
      { width: 500, height: 500 },
    );
    expect(rect).toEqual({ left: 50, top: 175, width: 200, height: 100 });
  });

  it('возвращает нули при нулевых размерах контейнера или изображения', () => {
    expect(
      mapBboxToDisplay([10, 10, 50, 50], { width: 0, height: 500 }, { width: 500, height: 500 }),
    ).toEqual({ left: 0, top: 0, width: 0, height: 0 });
    expect(
      mapBboxToDisplay([10, 10, 50, 50], { width: 500, height: 500 }, { width: 0, height: 500 }),
    ).toEqual({ left: 0, top: 0, width: 0, height: 0 });
  });
});
