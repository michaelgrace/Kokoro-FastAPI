import tailwindTypography from "@tailwindcss/typography";
import type { Config } from "tailwindcss";
import tailwindAnimate from "tailwindcss-animate";

export default {
  darkMode: ["class"],
  content: [
    "./src/pages/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/components/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/app/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        background: "hsl(var(--background))",
        foreground: "hsl(var(--foreground))",
        card: {
          DEFAULT: "hsl(var(--card))",
          foreground: "hsl(var(--card-foreground))",
        },
        popover: {
          DEFAULT: "hsl(var(--popover))",
          foreground: "hsl(var(--popover-foreground))",
        },
        primary: {
          DEFAULT: "hsl(var(--primary))",
          foreground: "hsl(var(--primary-foreground))",
        },
        secondary: {
          DEFAULT: "hsl(var(--secondary))",
          foreground: "hsl(var(--secondary-foreground))",
        },
        muted: {
          DEFAULT: "hsl(var(--muted))",
          foreground: "hsl(var(--muted-foreground))",
        },
        accent: {
          DEFAULT: "hsl(var(--accent))",
          foreground: "hsl(var(--accent-foreground))",
        },
        destructive: {
          DEFAULT: "hsl(var(--destructive))",
          foreground: "hsl(var(--destructive-foreground))",
        },
        border: "hsl(var(--border))",
        input: "hsl(var(--input))",
        ring: "hsl(var(--ring))",
        chart: {
          "1": "hsl(var(--chart-1))",
          "2": "hsl(var(--chart-2))",
          "3": "hsl(var(--chart-3))",
          "4": "hsl(var(--chart-4))",
          "5": "hsl(var(--chart-5))",
        },
        producer: {
          bg: {
            primary: "var(--producer-bg-primary)",
            secondary: "var(--producer-bg-secondary)",
            tertiary: "var(--producer-bg-tertiary)",
          },
          text: {
            primary: "var(--producer-text-primary)",
            secondary: "var(--producer-text-secondary)",
            muted: "var(--producer-text-muted)",
          },
          input: "var(--producer-input)",
          card: "var(--producer-card)",
          hover: "var(--producer-hover)",
          blue: "var(--producer-blue)",
          "blue-hover": "var(--producer-blue-hover)",
          "blue-bg": "var(--producer-blue-bg)",
          border: "var(--producer-border)",
          upload: "var(--producer-upload)",
          "upload-hover": "var(--producer-upload-hover)",
          "preview-bg": "var(--producer-preview-bg)",
          "preview-icon": "var(--producer-preview-icon)",
        },
      },
      fontFamily: {
        sans: [
          'system-ui',
          '-apple-system',
          'BlinkMacSystemFont',
          '"Segoe UI"',
          'Roboto',
          '"Helvetica Neue"',
          'Arial',
          'sans-serif',
        ],
      },
      fontSize: {
        11: "11px",
        12: "12px",
        13: "13px",
        14: "14px",
        15: "15px",
        20: "20px",
        24: "24px",
      },
      letterSpacing: {
        "tight-xs": "-0.01em",
        "tight-sm": "-0.02em",
        "tight-md": "-0.03em",
      },
      spacing: {
        gutter: "25px",
      },
      gridTemplateColumns: {
        producer: "240px 1fr 360px",
      },
      maxWidth: {
        producer: "1920px",
      },
      screens: {
        md: "768px",
        lg: "1024px",
        xl: "1201px",
      },
      borderRadius: {
        lg: "var(--radius)",
        md: "calc(var(--radius) - 2px)",
        sm: "calc(var(--radius) - 4px)",
      },
    },
  },
  plugins: [tailwindAnimate, tailwindTypography],
} satisfies Config;
