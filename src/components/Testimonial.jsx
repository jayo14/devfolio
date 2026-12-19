import PlusCorner from "./PlusCorner.jsx";
import { Container } from "./Container.jsx";

// Real client feedback only, quoted as the client wrote it.
const testimonials = [
  {
    name: "Nexa Esports",
    quote: "Ws for John! You're too good, you just dey burst my brain",
    logo: "/clients/nexa-esports.webp",
  },
];

const Testimonial = () => (
  <section id="testimonial" className="original-testimonial bg-black text-white" aria-label="Client Testimonials">
    <Container>
      <div className="section-heading centered">
        <p className="eyebrow">// Testimonial</p>
        <h2>
          Client feedback <span>matters</span>
        </h2>
      </div>
      <div className="mt-12 flex flex-wrap justify-center gap-6">
        {testimonials.map(({ name, quote, logo }) => (
          <figure key={name} className="testimonial-card relative m-0 w-full max-w-[560px] border border-line">
            <PlusCorner corner="bottom-right" color="accent" />
            <blockquote className="testimonial-quote">&ldquo;{quote}&rdquo;</blockquote>
            <figcaption className="testimonial-client mt-10 flex items-center gap-4">
              <img src={logo} alt="" width="50" height="50" className="testimonial-client-image" loading="lazy" />
              <p className="testimonial-client-name">{name}</p>
            </figcaption>
          </figure>
        ))}
      </div>
    </Container>
  </section>
);

export default Testimonial;
