import ContextBar from './components/ContextBar.jsx';
import ExerciseSheet from './components/ExerciseSheet.jsx';
import ExerciseSidebar from './components/ExerciseSidebar.jsx';
import HomePage from './components/HomePage.jsx';
import Header from './components/Header.jsx';
import Modals from './components/Modals.jsx';
import PortugueseSubjectPage from './components/PortugueseSubjectPage.jsx';
import ToastViewport from './components/ToastViewport.jsx';
import { useAppStore } from './store/AppStore.jsx';
import useDarkMode from './hooks/useDarkMode.js';

export default function App() {
  useDarkMode();
  const { state, actions } = useAppStore();

  return (
    <div className="flex min-h-screen flex-col bg-[#F4F6F9] font-sans text-[16px] text-slate-800 antialiased dark:bg-slate-950 dark:text-slate-100">
      <ToastViewport />
      <Header />
      {state.page === 'home' ? (
        <HomePage />
      ) : state.page === 'subject' ? (
        <PortugueseSubjectPage />
      ) : (
        <>
          <div className="mx-auto flex w-full max-w-6xl items-center px-4 pt-4 sm:px-6">
            <button
              type="button"
              onClick={actions.goHome}
              className="inline-flex items-center gap-2 rounded-xl px-2 py-1 text-sm font-semibold text-teal-800 transition hover:bg-teal-50 dark:text-teal-200 dark:hover:bg-teal-950/50"
            >
              <span aria-hidden="true">←</span> Voltar às matérias
            </button>
            <span className="ml-auto text-xs font-medium text-slate-500 dark:text-slate-400">
              Matemática
            </span>
          </div>
          <ContextBar />
          <main className="mx-auto grid w-full max-w-6xl flex-1 grid-cols-1 items-start gap-6 px-4 py-6 sm:px-6 lg:grid-cols-12">
            <ExerciseSidebar />
            <ExerciseSheet />
          </main>
        </>
      )}
      <Modals />
    </div>
  );
}
