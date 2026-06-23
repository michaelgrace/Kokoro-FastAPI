type Props = {
  terms: string[];
};

export default function ComposerOverlayBlacklistTermsReadOnly({ terms }: Props) {
  return (
    <div>
      <label className="block text-13 font-semibold text-producer-text-primary mb-3">
        Blacklist Terms (System Default - Read Only)
      </label>
      <textarea
        readOnly
        value={terms.join(', ') || 'Loading...'}
        className="w-full px-3 py-2.5 rounded-lg border border-producer-border bg-producer-bg-tertiary text-producer-text-muted text-12 resize-none"
        rows={4}
      />
      <p className="text-11 text-producer-text-muted mt-2">
        These overused AI terms are automatically avoided during content generation.
      </p>
    </div>
  );
}
