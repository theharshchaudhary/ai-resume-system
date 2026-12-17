import { useEffect } from 'react';
import { AuthProvider, useAuth } from '@/context/AuthContext';
import { ToastProvider } from '@/context/ToastContext';
import { RouterProvider, useRouter } from '@/context/RouterContext';
import { ResultProvider } from '@/context/ResultContext';
import { LandingPage } from '@/pages/LandingPage';
import { MarketingPage } from '@/pages/MarketingPage';
import { GuestPage } from '@/pages/GuestPage';
import { ResultsPage } from '@/pages/ResultsPage';
import { DashboardLayout } from '@/components/layout/DashboardLayout';
import { UploadPage } from '@/pages/dashboard/UploadPage';
import { RecruiterPage } from '@/pages/dashboard/RecruiterPage';
import { MyResumesPage } from '@/pages/dashboard/MyResumesPage';
import { ProfilePage } from '@/pages/dashboard/ProfilePage';
import { ChatWidget } from '@/components/chat/ChatWidget';
import { SetupPage } from '@/pages/SetupPage';
import { setupApi } from '@/lib/api';

function RoutedContent() {
  const { route, navigate } = useRouter();
  const { isAuthenticated } = useAuth();

  // First run: send the visitor to the setup page until it's finished.
  useEffect(() => {
    setupApi
      .state()
      .then((s) => {
        if (!s.setup_done && !s.demo_mode) navigate({ name: 'setup' });
      })
      .catch(() => {});
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // Redirect logic: protect dashboard routes; redirect authenticated users away from landing
  useEffect(() => {
    if (route.name === 'dashboard' && !isAuthenticated) {
      navigate({ name: 'landing' });
    }
    if ((route.name === 'landing' || route.name === 'home') && isAuthenticated) {
      navigate({ name: 'dashboard', section: 'upload' });
    }
  }, [route, isAuthenticated, navigate]);

  if (route.name === 'setup') {
    return <SetupPage />;
  }

  if (route.name === 'guest') {
    return <GuestPage />;
  }

  if (route.name === 'results') {
    return <ResultsPage source={route.source} />;
  }

  if (route.name === 'dashboard') {
    if (!isAuthenticated) {
      return <LandingPage />;
    }
    return (
      <>
        <DashboardLayout section={route.section}>
          {route.section === 'upload' && <UploadPage />}
          {route.section === 'recruiter' && <RecruiterPage />}
          {route.section === 'resumes' && <MyResumesPage />}
          {route.section === 'profile' && <ProfilePage />}
        </DashboardLayout>
        <ChatWidget />
      </>
    );
  }

  if (route.name === 'landing') {
    if (isAuthenticated) {
      return null; // effect will redirect
    }
    return <LandingPage />;
  }

  // home (default, unauthenticated marketing page)
  if (isAuthenticated) {
    return null; // effect will redirect
  }
  return <MarketingPage />;
}

function App() {
  return (
    <ToastProvider>
      <AuthProvider>
        <ResultProvider>
          <RouterProvider>
            <RoutedContent />
          </RouterProvider>
        </ResultProvider>
      </AuthProvider>
    </ToastProvider>
  );
}

export default App;
