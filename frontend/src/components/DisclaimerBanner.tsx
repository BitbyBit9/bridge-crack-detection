import React from 'react';
import { AlertTriangle } from 'lucide-react';

export const DisclaimerBanner: React.FC = () => {
  return (
    <div className="bg-amber-50 border-l-4 border-amber-500 p-3 rounded-r-md text-xs text-amber-900 flex items-center space-x-2.5 my-3 shadow-sm">
      <AlertTriangle className="w-4 h-4 text-amber-600 flex-shrink-0" />
      <div>
        <span className="font-bold">Engineering Inspection Advisory: </span>
        Automated crack detection and severity assessment is intended for preliminary inspection assistance. Final structural assessment must be performed by a qualified structural engineer.
      </div>
    </div>
  );
};

