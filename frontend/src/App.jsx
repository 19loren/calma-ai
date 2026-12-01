import ContextBar from './components/ContextBar.jsx';
import ExerciseSheet from './components/ExerciseSheet.jsx';
import ExerciseSidebar from './components/ExerciseSidebar.jsx';
import Header from './components/Header.jsx';
import Modals from './components/Modals.jsx';
import ToastViewport from './components/ToastViewport.jsx';
import useDarkMode from './hooks/useDarkMode.js';

export default function App() {
  useDarkMode();

  return (
    <div className="flex min-h-screen flex-col bg-[#F4F6F9] font-sans text-[16px] text-slate-800 antialiased dark:bg-slate-950 dark:text-slate-100">
      <ToastViewport />
      <Header />
      <ContextBar />
      <main className="mx-auto grid w-full max-w-6xl flex-1 grid-cols-1 items-start gap-6 px-4 py-6 sm:px-6 lg:grid-cols-12">
        <ExerciseSidebar />
        <ExerciseSheet />
      </main>
      <Modals />
    </div>
  );
}
