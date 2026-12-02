import { Suspense, lazy } from 'react';
import { ParticleField } from './components/ParticleField';
import { SidebarNav } from './components/SidebarNav';
import { useAgentStore } from './store/useAgentStore';

const LandingPage = lazy(() => import('./pages/LandingPage'));
const DashboardPage = lazy(() => import('./pages/DashboardPage'));
const RunConsolePage = lazy(() => import('./pages/RunConsolePage'));
const TraceReplayPage = lazy(() => import('./pages/TraceReplayPage'));
const ToolsPage = lazy(() => import('./pages/ToolsPage'));
const DatasetsPage = lazy(() => import('./pages/DatasetsPage'));
const EvaluationPage = lazy(() => import('./pages/EvaluationPage'));
const SettingsPage = lazy(() => import('./pages/SettingsPage'));
const AdminPage = lazy(() => import('./pages/AdminPage'));

const PageLoader = () => (
  <div className="flex items-center justify-center h-64">
    <div className="w-8 h-8 rounded-full border-2 border-neon-cyan border-t-transparent animate-spin" />
  </div>
);

export function App() {
  const activePage = useAgentStore((s) => s.activePage);

  const renderPage = () => {
    switch (activePage) {
      case 'landing':
        return <LandingPage />;
      case 'dashboard':
        return <DashboardPage />;
      case 'console':
        return <RunConsolePage />;
      case 'replay':
        return <TraceReplayPage />;
      case 'tools':
        return <ToolsPage />;
      case 'datasets':
        return <DatasetsPage />;
      case 'evaluation':
        return <EvaluationPage />;
      case 'settings':
        return <SettingsPage />;
      case 'admin':
        return <AdminPage />;
      default:
        return <LandingPage />;
    }
  };

  return (
    <div className="min-h-screen bg-background text-slate-100 flex flex-col md:flex-row relative">
      <ParticleField />
      <SidebarNav />
      <main className="flex-1 relative z-10 p-4 sm:p-6 md:p-8 max-w-7xl w-full mx-auto overflow-y-auto">
        <Suspense fallback={<PageLoader />}>{renderPage()}</Suspense>
      </main>
    </div>
  );
}

export default App;
