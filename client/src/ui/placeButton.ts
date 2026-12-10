import { byId } from './dom';
import { placeButtonLabel } from './placeButtonModel';
import './placeButton.css';

const ICON = `<svg viewBox="-1 -1 12 14" width="22" height="26" shape-rendering="crispEdges" aria-hidden="true" focusable="false">
  <path d="M3 0h4v1h2v1h1v4H9v1H8v1H7v1H6v1H5V9H4V8H3V7H2V6H1V2h1V1h2z" fill="#ff6b5e" stroke="#0a0d13" stroke-width="1" />
  <path d="M4 2h2v1h1v2H6v1H4V5H3V3h1z" fill="#0a0d13" />
  <path d="M4 3h2v2H4z" fill="#ffd9d4" />
</svg>`;

export interface PlaceButton {
  /** 지금 장소 이름(예 '강남구')으로 글자·aria-label 갱신 */
  setTitle(title: string): void;
  /** 입장 전에는 숨김 (현황판 '장소 바꾸기'와 같은 시점) */
  setVisible(visible: boolean): void;
}

/** 맵 왼쪽 위 장소 바꾸기 버튼을 #stage 에 붙인다. 누르면 onClick (PlazaScene.openPlaceSwitch) */
export function setupPlaceButton(onClick: () => void): PlaceButton {
  const btn = document.createElement('button');
  btn.id = 'place-btn';
  btn.type = 'button';
  btn.className = 'px-btn px-place';
  btn.hidden = true;
  const name = document.createElement('span');
  name.className = 'px-label';
  btn.innerHTML = ICON;
  btn.append(name);
  btn.addEventListener('click', onClick);
  byId('stage').append(btn);
  const setTitle = (title: string): void => {
    const l = placeButtonLabel(title);
    name.textContent = l.text;
    btn.setAttribute('aria-label', l.aria);
    btn.title = l.aria;
  };
  setTitle('강남구');
  return { setTitle, setVisible: (v) => { btn.hidden = !v; } };
}
