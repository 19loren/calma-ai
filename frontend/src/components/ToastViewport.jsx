import { useAppStore } from '../store/AppStore.jsx';

export default function ToastViewport() {
  const { state, actions } = useAppStore();

  return (
    <div
      aria-live="polite"
      className="pointer-events-none fixed left-4 right-4 top-20 z-[60] flex flex-col items-end gap-2 sm:left-auto sm:w-80"
    >
      {state.toasts.map((toast) => (
        <div
          key={toast.id}
          onAnimationEnd={() => actions.removeToast(toast.id)}
          className="toast-msg rounded-2xl border border-amber-300 bg-white px-4 py-2.5 text-xs font-semibold text-slate-900 shadow-lg dark:border-amber-700 dark:bg-slate-800 dark:text-white sm:text-sm"
        >
          {toast.message}
        </div>
      ))}
    </div>
  );
}
