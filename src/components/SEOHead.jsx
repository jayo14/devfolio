import { useEffect } from "react";
import {
  SITE,
  webPageJsonLd,
  breadcrumbJsonLd,
  softwareApplicationJsonLd,
  articleJsonLd,
  absoluteUrl,
  DEFAULT_IMAGE_URL,
} from "../lib/seo.js";

/**
 * SEOHead
 * Injects canonical, Open Graph, Twitter, robots, and JSON-LD structured data
 * into <head> for the current route. Call once per page with page-specific props.
 *
 * Usage:
 *   <SEOHead
 *     path="/work/kova"
 *     title="Kova — Autonomous AI Web Agent"
 *     description="Kova shifts end-to-end web testing from brittle selectors..."
 *     imageUrl="/path/to/image.jpg"
 *     breadcrumbs={[{name:"Home",url:"/"},{name:"Work",url:"/work"},{name:"Kova"}]}
 *     type="project" | "article" | "page"
 *     project={{ field, technologies, client, role, completedDate }}
 *     article={{ datePublished, dateModified, author, tags }}
 *   />
 */
export default function SEOHead({
  path = "/",
  title = SITE.fullName,
  description = SITE.description,
  imageUrl = DEFAULT_IMAGE_URL,
  type = "page", // page | project | article
  breadcrumbs = [],
  project = null,
  article = null,
  noindex = false,
} = {}) {
  const url = absoluteUrl(path);
  const canonical = url;
  const ogImage = imageUrl;

  // Append brand suffix to titles that lack it, capped at ~60 chars for SERPs.
  const BRAND = " | CodeGallantX";
  const hasBrand = /CodeGallantX/i.test(title);
  const displayTitle = hasBrand ? title : (title + BRAND).slice(0, 60);

  useEffect(() => {
    // Only run in browser
    if (typeof document === "undefined") return;

    // ── Title ──
    document.title = displayTitle;

    // ── Meta tags helper ──
    function setMeta(attrKey, attrValue, nameOrProperty = "name") {
      let el = document.querySelector(
        `meta[${nameOrProperty}="${escapeCss(attrKey)}"]`
      );
      if (!el) {
        el = document.createElement("meta");
        el.setAttribute(nameOrProperty, attrKey);
        document.head.appendChild(el);
      }
      el.setAttribute("content", attrValue);
    }

    // Robots
    setMeta("robots", noindex ? "noindex,nofollow" : "index,follow,max-snippet:-1,max-image-preview:large,max-video-preview:-1");

    // Canonical
    let link = document.querySelector('link[rel="canonical"]');
    if (!link) {
      link = document.createElement("link");
      link.rel = "canonical";
      document.head.appendChild(link);
    }
    link.href = canonical;

    // Open Graph
    setMeta("og:type", type === "article" ? "article" : "website", "property");
    setMeta("og:url", url, "property");
    setMeta("og:title", displayTitle, "property");
    setMeta("og:description", description, "property");
    setMeta("og:image", ogImage, "property");
    setMeta("og:site_name", SITE.fullName, "property");
    setMeta("og:locale", "en_US", "property");

    // Twitter
    setMeta("twitter:card", "summary_large_image");
    setMeta("twitter:title", displayTitle);
    setMeta("twitter:description", description);
    setMeta("twitter:image", ogImage);

    // ── JSON-LD: clear previous page-level schemas, re-inject ──
    document.querySelectorAll('script[type="application/ld+json"][data-seo-page]').forEach((el) => el.remove());

    const pageSchemas = [];
    // WebPage + Breadcrumb on every public page
    pageSchemas.push(jsonLdTagWrapper(webPageJsonLd({ path, title: displayTitle, description, imageUrl })));
    if (breadcrumbs.length) {
      pageSchemas.push(jsonLdTagWrapper(breadcrumbJsonLd(breadcrumbs)));
    }
    // Route-specific
    if (type === "project" && project) {
      pageSchemas.push(
        jsonLdTagWrapper(
          softwareApplicationJsonLd({
            path,
            title,
            description,
            imageUrl,
            field: project.field,
            technologies: project.technologies || [],
            client: project.client,
            role: project.role,
            completedDate: project.completedDate,
          })
        )
      );
    } else if (type === "article" && article) {
      pageSchemas.push(
        jsonLdTagWrapper(
          articleJsonLd({
            path,
            title,
            description,
            imageUrl,
            datePublished: article.datePublished,
            dateModified: article.dateModified,
            author: article.author,
            tags: article.tags || [],
          })
        )
      );
    }

    const wrapper = document.createElement("div");
    wrapper.innerHTML = pageSchemas.join("\n");
    wrapper.querySelectorAll("script").forEach((script) => {
      script.setAttribute("data-seo-page", "1");
      document.head.appendChild(script);
    });
  }, [path, title, description, imageUrl, type, breadcrumbs, project, article, noindex]);

  return null;
}

function escapeCss(value) {
  return String(value).replace(/[\\"']/g, "\\$&");
}

function jsonLdTagWrapper(data) {
  const payload = JSON.stringify(data, null, 2);
  const escaped = payload.replace(/</g, "\\u003c").replace(/>/g, "\\u003e");
  return `<script type="application/ld+json" data-seo-page="1">${escaped}</script>`;
}

