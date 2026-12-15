export type Word = { w: string; start: number; end: number };
export type Tok = { t: string; c: string };
export type SceneType =
  | "hook" | "repo_card" | "problem" | "file_tree" | "code" | "terminal" | "features" | "verdict" | "cta";

export type ReelScene = {
  type: SceneType;
  voice: string;
  onscreen: string;
  durationSec: number;
  audio: string | null;
  words: Word[];
  code_path: string | null;
  code_start_line: number | null;
  highlight_lines: number[] | null;
  code_tokens: Tok[][] | null;
  tree_highlight: string[] | null;
  tree_rows?: string[] | null;
  commands: string[] | null;
  bullets: string[] | null;
  verdict_score: number | null;
  verdict_for: string | null;
  verdict_catch: string | null;
};

export type RepoMeta = {
  owner: string;
  name: string;
  url: string;
  description: string;
  stars: number | null;
  forks: number | null;
  license: string | null;
  languages: { name: string; pct: number; color: string }[];
};

export type ReelProps = {
  meta: RepoMeta;
  tree: string[];
  avatar: string | null;
  cut: "short" | "long";
  brand: string;
  scenes: ReelScene[];
};
