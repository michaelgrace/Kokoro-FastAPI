import type { StudioAppLink } from "./studio-app-switcher";

// Alphabetical by label
export const STUDIO_APPS: StudioAppLink[] = [
  {
    id: "composer",
    label: "Composer",
    href: "/composer",
    description: "Content generation & knowledge bases",
  },
  {
    id: "curator",
    label: "Curator",
    href: "/curator",
    description: "Media curation & organization",
  },
  {
    id: "tools",
    label: "Free Tools",
    href: "/tools",
    description: "Utilities and admin tools",
  },
  {
    id: "marketer",
    label: "Marketer",
    href: "/marketer",
    description: "Marketing automation",
  },
  {
    id: "producer",
    label: "Producer",
    href: "/producer",
    description: "Video production & rendering",
  },
  {
    id: "publisher",
    label: "Publisher",
    href: "/publisher",
    description: "Multi-platform publishing",
    comingSoon: true,
  },
];
