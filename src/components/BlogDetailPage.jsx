import { Container } from "./Container.jsx";
import Footer from "./Footer.jsx";
import SEOHead from "./SEOHead.jsx";
import { originalAssets } from "../lib/siteData.js";

const articles = {
  "/blog/ui-ux-for-developers-the-power-of-simplicity": {
    title: "UI/UX for Developers: The Power of Simplicity",
    image: originalAssets.blogImages[0],
    tags: ["UI/UX", "Frontend", "Design", "Simplicity"],
  },
  "/blog/hubfolio-agency-revolutionizes-work-with-the-power-of-ai-driven": {
    title: "Hubfolio agency revolutionizes work with the power of AI-Driven",
    image: originalAssets.blogImages[1],
    tags: ["AI", "Automation", "Agency", "Productivity"],
  },
};

const paragraphs = [
  "Great developer tools and agency work both rest on the same principle: reduce the effort required to understand and act. Simplicity in UI means consistent components, generous whitespace, and a clear visual hierarchy so users can scan, comprehend, and complete tasks without friction.",
  "Visual hierarchy guides attention. Use size, weight, color, and spacing to signal what matters most on the screen, and reserve the strongest emphasis for the primary action you want the user to take.",
  "Whitespace is not empty space—it is a design tool that separates related ideas, lowers cognitive load, and makes dense technical content approachable.",
  "Accessibility belongs in the foundation, not the finish. Sufficient contrast, keyboard operability, and clear labels ensure the interface works for everyone, including people using assistive technology.",
];

export default function BlogDetailPage({ path }) {
  const article = articles[path] || articles[Object.keys(articles)[0]];
  const datePublished = "2025-04-22";
  return (
    <main>
      <SEOHead
        path={path}
        title={article.title}
        description={`Engineering insight: ${article.title}. Practical patterns for modern web development and product design.`}
        imageUrl={article.image}
        type="article"
        breadcrumbs={[
          { name: "Home", url: "/" },
          { name: "Blog", url: "/blog" },
          { name: article.title },
        ]}
        article={{
          datePublished,
          dateModified: datePublished,
          author: "Samuel John",
          tags: article.tags,
        }}
      />
      <section className="blog-detail">
        <Container>
          <div className="blog-detail-heading"><p className="eyebrow">JohnSmith</p><time dateTime="2025-04-22">Apr 22, 2025</time><h1>{article.title}</h1></div>
          <img className="blog-detail-image" src={article.image} alt={article.title} />
          <div className="blog-detail-copy"><h2>Principles Behind Simpler, More Effective Interfaces</h2>{paragraphs.map((paragraph) => <p key={paragraph}>{paragraph}</p>)}</div>
        </Container>
      </section>
      <Footer />
    </main>
  );
}
