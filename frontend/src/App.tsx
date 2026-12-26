import React, { useState } from 'react';
import { AuthProvider, useAuth } from './context/AuthContext';
import { Sidebar } from './components/Sidebar';
import { Header } from './components/Header';
import { Login } from './pages/Login';

// 12 Mandatory Application Pages
import { Dashboard } from './pages/Dashboard';
import { Bridges } from './pages/Bridges';
import { Inspections } from './pages/Inspections';
import { ImageAnalysis } from './pages/ImageAnalysis';
import { LiveDetection } from './pages/LiveDetection';
import { VideoAnalysis } from './pages/VideoAnalysis';
import { SegmentationResults } from './pages/SegmentationResults';
import { HistoricalAnalysis } from './pages/HistoricalAnalysis';
import { AIAssistant } from './pages/AIAssistant';
import { Reports } from './pages/Reports';
import { ModelPerformance } from './pages/ModelPerformance';
import { Settings } from './pages/Settings';

const AuthenticatedShell: React.FC = () => {
  const { user, isInitializing } = useAuth();
  const [currentPage, setCurrentPage] = useState<string>('dashboard');
  const [selectedBridgeId, setSelectedBridgeId] = useState<number | undefined>(undefined);

  if (isInitializing) {
    return (
      <div className="h-screen flex items-center justify-center bg-slate-50 text-xs text-slate-500">
        Verifying engineer session...
      </div>
    );
  }

  if (!user) {
    return <Login />;
  }

  const navigateTo = (page: string, bridgeId?: number) => {
    if (bridgeId !== undefined) setSelectedBridgeId(bridgeId);
    setCurrentPage(page);
  };

  const pageTitles: { [key: string]: string } = {
    'dashboard': 'Structural Health & Inspection Dashboard',
    'bridges': 'Bridge Infrastructure Asset Registry',
    'inspections': 'Inspection Surveys & Defect Records',
    'image-analysis': 'Image Crack Detection & Severity Assessment',
    'live-detection': 'Real-Time Webcam Crack Detection',
    'video-analysis': 'Continuous Video Defect Analysis',
    'segmentation': 'Pixel-Level Crack Segmentation & Morphometry',
    'historical': 'Historical Defect Comparison & Progression',
    'ai-assistant': 'RAG Inspection Assistant & Technical Advisor',
    'reports': 'Automated Engineering Inspection Reports (17 Sections)',
    'model-performance': 'Model Evaluation & Runtime Telemetry',
    'settings': 'System Settings & Project Information',
  };

  const renderPage = () => {
    switch (currentPage) {
      case 'dashboard':
        return <Dashboard onNavigate={navigateTo} />;
      case 'bridges':
        return <Bridges onNavigate={navigateTo} />;
      case 'inspections':
        return <Inspections onNavigate={navigateTo} />;
      case 'image-analysis':
        return <ImageAnalysis />;
      case 'live-detection':
        return <LiveDetection />;
      case 'video-analysis':
        return <VideoAnalysis />;
      case 'segmentation':
        return <SegmentationResults />;
      case 'historical':
        return <HistoricalAnalysis initialBridgeId={selectedBridgeId} />;
      case 'ai-assistant':
        return <AIAssistant />;
      case 'reports':
        return <Reports />;
      case 'model-performance':
        return <ModelPerformance />;
      case 'settings':
        return <Settings />;
      default:
        return <Dashboard onNavigate={navigateTo} />;
    }
  };

  return (
    <div className="flex h-screen bg-slate-50 overflow-hidden font-sans">
      <Sidebar currentPage={currentPage} onPageChange={setCurrentPage} />
      <div className="flex-1 flex flex-col min-w-0 overflow-hidden">
        <Header title={pageTitles[currentPage] || 'Inspection Dashboard'} />
        <main className="flex-1 overflow-y-auto p-6 md:p-8">
          <div className="max-w-7xl mx-auto">
            {renderPage()}
          </div>
        </main>
      </div>
    </div>
  );
};

export const App: React.FC = () => {
  return (
    <AuthProvider>
      <AuthenticatedShell />
    </AuthProvider>
  );
};

export default App;
