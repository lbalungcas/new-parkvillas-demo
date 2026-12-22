// A window opened with the keyboard gives the focus back, once it closes, to what opened it.
import { useEffect, useState } from 'react';

export function useReturnFocus() {
  const [from] = useState(() => { const a = document.activeElement as HTMLElement | null; return a?.matches(':focus-visible') ? a : null; });
  useEffect(() => () => { setTimeout(() => { if (from?.isConnected) from.focus({ preventScroll: true }); }); }, [from]);
}
