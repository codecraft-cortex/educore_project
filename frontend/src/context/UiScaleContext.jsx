import React, { createContext, useContext, useEffect, useState } from 'react';

const STORAGE_KEY = 'educore-ui-scale';

export const UI_SCALES = [
  { id: 'normal', factor: 1 },
  { id: 'large', factor: 1.125 },
  { id: 'xlarge', factor: 1.25 },
];

const UiScaleContext = createContext(null);

function readStoredScale() {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (UI_SCALES.some((s) => s.id === raw)) return raw;
  } catch {
    /* ignore */
  }
  return 'normal';
}

function applyScale(id) {
  const entry = UI_SCALES.find((s) => s.id === id) || UI_SCALES[0];
  const root = document.documentElement;
  root.dataset.uiScale = entry.id;
  root.style.fontSize = `${16 * entry.factor}px`;
}

export function UiScaleProvider({ children }) {
  const [scaleId, setScaleId] = useState(readStoredScale);

  useEffect(() => {
    applyScale(scaleId);
    try {
      localStorage.setItem(STORAGE_KEY, scaleId);
    } catch {
      /* ignore */
    }
  }, [scaleId]);

  const value = {
    scaleId,
    setScaleId,
    factor: UI_SCALES.find((s) => s.id === scaleId)?.factor ?? 1,
  };

  return (
    <UiScaleContext.Provider value={value}>
      {children}
    </UiScaleContext.Provider>
  );
}

export function useUiScale() {
  const ctx = useContext(UiScaleContext);
  if (!ctx) {
    throw new Error('useUiScale must be used within UiScaleProvider');
  }
  return ctx;
}
