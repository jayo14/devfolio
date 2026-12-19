import { useEffect } from "react";
import { Container } from "./Container.jsx";
import Footer from "./Footer.jsx";
import SEOHead from "./SEOHead.jsx";
import { useAdminStore } from "../lib/adminStore.js";
import { ExternalLink } from "lucide-react";

export default function BlogPage() {
  const blogLinks = useAdminStore((s) => s.blogLinks);
  const fetchBlogLinks = useAdminStore((s) => s.fetchBlogLinks);

  useEffect(() => {
    if (blogLinks.length === 0) fetchBlogLinks();
  }, [blogLinks.length, fetchBlogLinks]);

  return (
    <main>
      <SEOHead
        path="/blog"
        title="Engineering Blog — CodeGallantX"
        description="Engineering notes on web development and software design by Samuel John (CodeGallantX)."
        breadcrumbs={[
          { name: "Home", url: "/" },
          { name: "Blog", url: "/blog" },
        ]}
      />
      <section className="blog-banner">
        <Container>
          <div className="section-heading"><p className="eyebrow">// Articles &amp; Insights</p><h1>Engineering Blog</h1><p className="mt-3 font-inconsolata text-sm text-neutral-400">Practical patterns in modern web development, AI/ML engineering, and product design.</p></div>
          {blogLinks.length > 0 && (
            <div className="mt-12 pt-12 border-t border-line">
              <div className="section-heading mb-10"><p className="eyebrow">// Articles &amp; Insights</p><h2>Publications &amp; <span>Articles</span></h2></div>
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-8">
                {blogLinks.map((blog) => (
                  <article key={blog.id} className="border border-line bg-[#080808] flex flex-col justify-between overflow-hidden group">
                    <div>
                      {blog.coverImage && (
                        <div className="aspect-[16/9] overflow-hidden">
                          <img src={blog.coverImage} alt={blog.title} className="w-full h-full object-cover transition-transform duration-300 group-hover:scale-105" loading="lazy" />
                        </div>
                      )}
                      <div className="p-6">
                        <span className="inline-block uppercase tracking-wider text-xs font-mono font-bold px-2.5 py-1 mb-3 bg-accent text-black">{blog.platform || "Post"}</span>
                        <h3 className="text-xl font-medium mb-3 text-white group-hover:text-accent transition-colors">{blog.title}</h3>
                        {blog.date && <p className="font-mono text-xs text-neutral-400 mb-4">{blog.date}</p>}
                      </div>
                    </div>
                    <div className="p-6 pt-0">
                      <a href={blog.url} target="_blank" rel="noreferrer" className="inline-flex items-center gap-2 font-mono text-sm text-accent hover:text-white transition-colors">
                        Read the full article on {blog.platform || "the original platform"} <ExternalLink size={14} />
                      </a>
                    </div>
                  </article>
                ))}
              </div>
            </div>
          )}
        </Container>
      </section>
      <Footer />
    </main>
  );
}
