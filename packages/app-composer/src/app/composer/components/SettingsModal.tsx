'use client';

import { X } from 'lucide-react';
import { useEffect, useState } from 'react';

interface SettingsModalProps {
  isOpen: boolean;
  onClose: () => void;
  settings: UserSettings;
  onSave: (settings: UserSettings) => void;
}

interface UserSettings {
  scriptDuration: number;
  readingLevel: string;
  format: string;
  frameworks: string[];
}

export default function SettingsModal({ isOpen, onClose, settings, onSave }: SettingsModalProps) {
  // Local state that syncs with parent settings
  const [localSettings, setLocalSettings] = useState(settings);

  // Sync localSettings when settings prop changes (e.g., sidebar slider moved)
  useEffect(() => {
    setLocalSettings(settings);
  }, [settings]);

  if (!isOpen) return null;

  const handleSave = () => {
    onSave(localSettings);
    onClose();
  };

  const handleReset = () => {
    const defaults = {
      scriptDuration: 7,
      readingLevel: '8th grade',
      format: '3-Part Series',
      frameworks: ['storytelling', 'hero', 'problem-solution']
    };
    setLocalSettings(defaults);
  };

  return (
    <div className="fixed inset-0 bg-black/70 z-[100] flex items-center justify-center p-4">
      <div className="bg-producer-bg-secondary rounded-xl border border-producer-border max-w-2xl w-full max-h-[90vh] overflow-y-auto">
        {/* Header */}
        <div className="flex items-center justify-between p-5 border-b border-producer-border sticky top-0 bg-producer-bg-secondary z-10">
          <div className="flex items-center gap-3">
            <h2 className="text-20 font-bold text-producer-text-primary">
              Generation Settings
            </h2>
          </div>
          <button
            onClick={onClose}
            className="p-2 hover:bg-producer-hover rounded-lg transition-colors"
            aria-label="Close modal"
          >
            <X className="w-5 h-5 text-producer-text-muted" />
          </button>
        </div>

        {/* Content */}
        <div className="p-6 space-y-6">
          
          {/* FORMAT SECTION - TOP POSITION */}
          <div>
            <h3 className="text-15 font-bold text-producer-text-primary mb-3">Content Format</h3>
            <div className="grid grid-cols-3 gap-3">
              {[
                { value: 'Single Script', desc: 'One complete standalone script' },
                { value: '3-Part Series', desc: 'Break into 3 connected episodes' },
                { value: '5-Part Course', desc: 'Full course with 5 modules' }
              ].map((fmt) => (
                <button
                  key={fmt.value}
                  onClick={() => setLocalSettings({ ...localSettings, format: fmt.value })}
                  className={`p-3 rounded-lg border-2 text-center transition-all ${
                    localSettings.format === fmt.value
                      ? 'border-blue-500 bg-blue-500/10'
                      : 'border-producer-border bg-producer-bg-secondary hover:border-blue-500/50'
                  }`}
                >
                  <div className={`text-13 font-semibold ${
                    localSettings.format === fmt.value ? 'text-blue-400' : 'text-producer-text-primary'
                  }`}>
                    {fmt.value}
                  </div>
                  <div className="text-11 text-producer-text-muted mt-1">
                    {fmt.desc}
                  </div>
                </button>
              ))}
            </div>
          </div>

          {/* FRAMEWORKS SECTION - SECOND POSITION */}
          <div>
            <div className="flex items-center gap-2 mb-3">
              <h3 className="text-15 font-bold text-producer-text-primary">Story Frameworks</h3>
              <span className="text-12 text-producer-text-muted">
                ({localSettings.frameworks.length} selected)
              </span>
            </div>
            <div className="grid grid-cols-2 gap-3">
              {[
                { value: 'storytelling', label: 'Storytelling' },
                { value: 'hero', label: "Hero's Journey" },
                { value: 'problem-solution', label: 'Problem-Solution' },
                { value: 'before-after', label: 'Before-After' },
                { value: 'comparison', label: 'Comparison' },
                { value: 'educational', label: 'Educational' }
              ].map((fw) => (
                <label
                  key={fw.value}
                  className={`flex items-center gap-3 p-3 rounded-lg border-2 cursor-pointer transition-all ${
                    localSettings.frameworks.includes(fw.value)
                      ? 'border-blue-500 bg-blue-500/10'
                      : 'border-producer-border bg-producer-bg-secondary hover:border-blue-500/50'
                  }`}
                >
                  <input
                    type="checkbox"
                    checked={localSettings.frameworks.includes(fw.value)}
                    onChange={(e) => {
                      if (e.target.checked) {
                        setLocalSettings({ ...localSettings, frameworks: [...localSettings.frameworks, fw.value] });
                      } else {
                        setLocalSettings({ ...localSettings, frameworks: localSettings.frameworks.filter(f => f !== fw.value) });
                      }
                    }}
                    className="w-4 h-4 rounded border-producer-border text-blue-500 focus:ring-2 focus:ring-blue-500"
                  />
                  <span className={`text-13 font-medium ${
                    localSettings.frameworks.includes(fw.value) ? 'text-blue-400' : 'text-producer-text-primary'
                  }`}>
                    {fw.label}
                  </span>
                </label>
              ))}
            </div>
            <div className="text-11 text-producer-text-muted mt-2">
              Select one or more frameworks to guide script generation
            </div>
          </div>

          {/* READING LEVEL SECTION - THIRD POSITION */}
          <div>
            <h3 className="text-15 font-bold text-producer-text-primary mb-3">Reading Level</h3>
            <div className="grid grid-cols-2 gap-3">
              {['5th grade', '8th grade', '12th grade', 'College'].map((level) => (
                <button
                  key={level}
                  onClick={() => setLocalSettings({ ...localSettings, readingLevel: level })}
                  className={`p-3 rounded-lg border-2 text-14 font-semibold transition-all ${
                    localSettings.readingLevel === level
                      ? 'border-blue-500 bg-blue-500/10 text-blue-400'
                      : 'border-producer-border bg-producer-bg-secondary text-producer-text-primary hover:border-blue-500/50'
                  }`}
                >
                  {level}
                </button>
              ))}
            </div>
          </div>

          {/* TARGET LENGTH SECTION - BOTTOM POSITION */}
          <div>
            <h3 className="text-15 font-bold text-producer-text-primary mb-3">Target Script Length</h3>
            <div className="flex items-center gap-4 mb-2">
              <input
                type="range"
                min="1"
                max="15"
                value={localSettings.scriptDuration}
                onChange={(e) => setLocalSettings({ ...localSettings, scriptDuration: parseInt(e.target.value) })}
                className="flex-1 h-2 bg-producer-border rounded appearance-none cursor-pointer slider-thumb"
                style={{
                  background: `linear-gradient(to right, rgb(59, 130, 246) 0%, rgb(59, 130, 246) ${((localSettings.scriptDuration - 1) / 14) * 100}%, rgb(42, 42, 42) ${((localSettings.scriptDuration - 1) / 14) * 100}%, rgb(42, 42, 42) 100%)`
                }}
              />
              <div className="flex items-center gap-2 min-w-[100px]">
                <input
                  type="number"
                  min="1"
                  max="15"
                  value={localSettings.scriptDuration}
                  onChange={(e) => setLocalSettings({ ...localSettings, scriptDuration: parseInt(e.target.value) || 7 })}
                  className="w-16 px-3 py-2 text-14 font-bold text-center bg-producer-bg-secondary border border-producer-border rounded focus:outline-none focus:ring-2 focus:ring-blue-500"
                />
                <span className="text-12 text-producer-text-muted">min</span>
              </div>
            </div>
            <div className="flex justify-between text-11 text-producer-text-muted">
              <span>1 min (Quick)</span>
              <span>15 min (In-Depth)</span>
            </div>
          </div>
        </div>

        {/* Footer */}
        <div className="flex items-center justify-between p-5 border-t border-producer-border sticky bottom-0 bg-producer-bg-secondary">
          <button
            onClick={handleReset}
            className="px-4 py-2.5 rounded-lg text-14 font-semibold text-producer-text-muted hover:text-producer-text-primary border border-producer-border hover:border-blue-500/50 transition-colors"
          >
            Reset to Defaults
          </button>
          <div className="flex gap-3">
            <button
              onClick={onClose}
              className="px-6 py-2.5 rounded-lg text-14 font-semibold text-producer-text-primary hover:bg-producer-hover transition-colors"
            >
              Cancel
            </button>
            <button
              onClick={handleSave}
              className="px-6 py-2.5 rounded-lg text-14 font-semibold text-white bg-blue-600 hover:bg-blue-700 transition-colors"
            >
              Save Changes
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
