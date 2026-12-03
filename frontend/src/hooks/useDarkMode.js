import { useEffect } from 'react';
import { useAppStore } from '../store/AppStore.jsx';

export default function useDarkMode() {
  const { state } = useAppStore();

  useEffect(() => {
    document.documentElement.classList.toggle('dark', state.darkMode);
  }, [state.darkMode]);
}
