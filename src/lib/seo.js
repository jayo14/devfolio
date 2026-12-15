/**
 * SEO / GEO helpers for CodeGallantX portfolio.
 * Centralizes canonical metadata, Open Graph, Twitter cards, and JSON-LD
 * structured data so every public route is machine-readable for search
 * engines and AI answer engines (Google AI Overviews, ChatGPT Search,
 * Perplexity, Claude, Gemini).
 */

export const SITE = {
  name: "CodeGallantX",
  fullName: "CodeGallantX - Samuel John Portfolio",
  url: "https://samueljohn.vercel.app",
  email: "johnayobami77@proton.me",
  phone: "+2348067954912",
  description:
    "Full-stack engineer and product designer portfolio by Samuel John, showcasing selected web applications, product design, AI/ML engineering, testimonials, and contact details.",
  twitter: "@JohnASamue24013",
};

export const LOGO_URL =
  "https://cdn.prod.website-files.com/67fcb048fa0321997d843f04/67fcc14dad82dcc3c1e3c98f_fb7499b361b41cce0650881b6dc1f265_logo-2x.png";
export const DEFAULT_IMAGE_URL =
  "https://cdn.prod.website-files.com/67fcb048fa0321997d843f04/681041be80af3b5ad83190e6_e17493dd07376337091a4af886d66994_services-bg.webp";

const SOCIAL = {
  github: "https://github.com/jayo14/",
  twitter: "https://x.com/JohnASamue24013",
  linkedin: "https://linkedin.com/in/john-samuel-cgx",
  whatsapp: "https://wa.me/2348067954912",
};

export function escapeHtml(text) {
  if (!text) return "";
  return String(text)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#039;");
}

export function absoluteUrl(path = "/") {
  const base = SITE.url.replace(/\/$/, "");
  const p = path.startsWith("/") ? path : `/${path}`;
  return `${base}${p}`;
}

export function organizationJsonLd() {
  return {
    "@context": "https://schema.org",
    "@type": "Organization",
    "@id": `${SITE.url}/#organization`,
    name: SITE.fullName,
    alternateName: "CodeGallantX",
    url: SITE.url,
    logo: LOGO_URL,
    image: LOGO_URL,
    description: SITE.description,
    email: SITE.email,
    telephone: SITE.phone,
    address: {
      "@type": "PostalAddress",
      addressCountry: "NG",
    },
    contactPoint: [
      {
        "@type": "ContactPoint",
        telephone: SITE.phone,
        contactType: "customer service",
        availableLanguage: ["en"],
        email: SITE.email,
      },
    ],
    sameAs: [
      SOCIAL.github,
      SOCIAL.twitter,
      SOCIAL.linkedin,
      SOCIAL.whatsapp,
    ],
    founder: {
      "@type": "Person",
      name: "Samuel John",
      url: SITE.url,
      jobTitle: "Full-Stack Engineer & Product Designer",
    },
  };
}

export function websiteJsonLd() {
  return {
    "@context": "https://schema.org",
    "@type": "WebSite",
    "@id": `${SITE.url}/#website`,
    url: SITE.url,
    name: SITE.fullName,
    description: SITE.description,
    publisher: { "@id": `${SITE.url}/#organization` },
    potentialAction: {
      "@type": "SearchAction",
      target: `${SITE.url}/search?q={search_term_string}`,
      "query-input": "required name=search_term_string",
    },
  };
}

export function jsonLdTag(data) {
  const payload = JSON.stringify(data, null, 2);
  return `<script type="application/ld+json">${escapeHtml(payload)}</script>`;
}

export function sitewideJsonLdHtml() {
  return [organizationJsonLd(), websiteJsonLd()].map(jsonLdTag).join("\n");
}

export function webPageJsonLd({
  path,
  title,
  description,
  imageUrl = DEFAULT_IMAGE_URL,
  datePublished,
  dateModified,
  author = "Samuel John",
} = {}) {
  return {
    "@context": "https://schema.org",
    "@type": "WebPage",
    "@id": `${absoluteUrl(path)}#webpage`,
    url: absoluteUrl(path),
    name: title,
    headline: title,
    description: description,
    image: imageUrl,
    isPartOf: { "@id": `${SITE.url}/#website` },
    publisher: { "@id": `${SITE.url}/#organization` },
    author: {
      "@type": "Person",
      name: author,
    },
    ...(datePublished ? { datePublished } : {}),
    ...(dateModified ? { dateModified } : {}),
    inLanguage: "en",
    isFamilyFriendly: true,
    audience: {
      "@type": "Audience",
      audienceType: "Clients, recruiters, engineering teams",
    },
  };
}

export function breadcrumbJsonLd(items = []) {
  const listItems = items.map((item, index) => ({
    "@type": "ListItem",
    position: index + 1,
    name: item.name,
    item: item.url ? absoluteUrl(item.url) : undefined,
  }));
  return {
    "@context": "https://schema.org",
    "@type": "BreadcrumbList",
    "@id": `${SITE.url}/#breadcrumb`,
    itemListElement: listItems,
  };
}

export function softwareApplicationJsonLd({
  path,
  title,
  description,
  imageUrl,
  field,
  technologies = [],
  client,
  role,
  completedDate,
} = {}) {
  return {
    "@context": "https://schema.org",
    "@type": "SoftwareApplication",
    "@id": `${absoluteUrl(path)}#app`,
    name: title,
    applicationCategory: field || "Web Application",
    operatingSystem: "Web",
    description: description,
    image: imageUrl || DEFAULT_IMAGE_URL,
    url: absoluteUrl(path),
    publisher: { "@id": `${SITE.url}/#organization` },
    author: {
      "@type": "Person",
      name: client || "Samuel John",
    },
    datePublished: completedDate,
    featureList: technologies,
    audience: {
      "@type": "Audience",
      audienceType: field || "Full-Stack Development",
    },
  };
}

export function articleJsonLd({
  path,
  title,
  description,
  imageUrl,
  datePublished,
  dateModified,
  author = "Samuel John",
  tags = [],
} = {}) {
  return {
    "@context": "https://schema.org",
    "@type": "TechArticle",
    "@id": `${absoluteUrl(path)}#article`,
    headline: title,
    description: description,
    image: imageUrl || DEFAULT_IMAGE_URL,
    url: absoluteUrl(path),
    datePublished,
    dateModified: dateModified || datePublished,
    author: {
      "@type": "Person",
      name: author,
      url: SITE.url,
    },
    publisher: {
      "@type": "Organization",
      name: SITE.fullName,
      url: SITE.url,
      logo: LOGO_URL,
    },
    inLanguage: "en",
    keywords: tags,
    audience: {
      "@type": "Audience",
      audienceType: "Developers, engineers, product teams",
    },
  };
}