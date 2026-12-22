// Step 5: the copy that goes with each upload, per platform. Nothing here posts anything.
export function buildSidecar(sb, meta, cut, seconds) {
  const p = sb.platforms;
  const tags = p.hashtags.map((h) => (h.startsWith("#") ? h : `#${h}`));
  const label = "Narration is AI-generated. Not affiliated with the repo's authors.";
  const common = { repo: meta.url, cut, seconds: Math.round(seconds * 10) / 10, angle: sb.angle, pinned_comment: p.pinned_comment };
  if (cut === "short") {
    return {
      ...common,
      tiktok: { caption: `${p.tiktok_caption}\n\n${tags.join(" ")}`, ai_label: true },
      instagram: { caption: `${p.instagram_caption}\n\nRepo: ${meta.url}\n${label}\n\n${tags.join(" ")}`, ai_label: true },
      youtube_short: { title: p.youtube_short_title, description: `${p.youtube_description}\n\n${tags.join(" ")} #shorts`, altered_or_synthetic: true },
    };
  }
  return { ...common, youtube: { title: p.youtube_long_title, description: `${p.youtube_description}\n\n${tags.join(" ")}`, altered_or_synthetic: true } };
}
