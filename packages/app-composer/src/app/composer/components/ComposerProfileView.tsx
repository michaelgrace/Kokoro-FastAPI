"use client";

import { CircleUserRound } from "lucide-react";

export type ComposerProfileViewProps = {
  name: string;
  email: string;
  onClose: () => void;
};

export default function ComposerProfileView({ name, email, onClose }: ComposerProfileViewProps) {
  return (
    <div className="flex flex-col items-center justify-center h-full">
      <div className="bg-producer-card border border-producer-border rounded-xl p-8 max-w-md w-full">
        <div className="flex flex-col items-center mb-6">
          <div className="w-20 h-20 rounded-full bg-gradient-to-br from-blue-500 to-purple-600 flex items-center justify-center mb-4">
            <CircleUserRound className="w-12 h-12 text-white" />
          </div>
          <h2 className="text-xl font-bold text-producer-text-primary">Profile</h2>
        </div>

        <div className="space-y-4">
          <div className="bg-producer-bg-tertiary rounded-lg p-4">
            <div className="text-11 font-semibold text-producer-text-muted uppercase tracking-wider mb-1">
              Name
            </div>
            <div className="text-15 font-semibold text-producer-text-primary">{name}</div>
          </div>

          <div className="bg-producer-bg-tertiary rounded-lg p-4">
            <div className="text-11 font-semibold text-producer-text-muted uppercase tracking-wider mb-1">
              Email
            </div>
            <div className="text-15 font-semibold text-producer-text-primary">{email}</div>
          </div>
        </div>

        <button
          onClick={onClose}
          className="mt-6 w-full py-3 px-4 rounded-lg bg-producer-bg-tertiary hover:bg-producer-hover border border-producer-border text-producer-text-primary text-13 font-semibold transition-colors"
        >
          Close
        </button>
      </div>
    </div>
  );
}
