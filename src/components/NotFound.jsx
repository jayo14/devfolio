import Navbar from "./Navbar.jsx";
import Footer from "./Footer.jsx";
import SEOHead from "./SEOHead.jsx";
import { SITE } from "../lib/seo.js";
import { Container } from "./Container.jsx";

export default function NotFound() {
  return (
    <main>
      <SEOHead
        path="/404"
        title="Page Not Found"
        description={`The page you are looking for does not exist or has been moved. Return to ${SITE.name} or send us a message.`}
        noindex={true}
        breadcrumbs={[{ name: "Home", url: "/" }, { name: "Page Not Found" }]}
      />
      <Navbar />
      <section className="not-found">
        <Container>
          <div className="not-found-code" aria-hidden="true"><span>4</span><span>0</span><span>4</span></div>
          <h1>Page Not Found</h1>
          <p>The page you're looking for doesn't exist or has been moved.</p>
          <a href="/" className="outline-button">Return Home</a>
        </Container>
      </section>
      <Footer />
    </main>
  );
}
