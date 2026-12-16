import { useState } from "react";
import { motion } from "framer-motion";
import { FaWhatsapp } from "react-icons/fa6";
import { ArrowUpRight } from "lucide-react";
import { EASE, DUR } from "../lib/easing.js";

export function WhatsappButton({ className = "" }) {
  const [hovered, setHovered] = useState(false);

  return (
    <motion.a
      href="https://wa.me/2348096044860"
      target="_blank"
      rel="noopener noreferrer"
      onHoverStart={() => setHovered(true)}
      onHoverEnd={() => setHovered(false)}
      whileTap={{ scale: 0.97 }}
      aria-label="Chat with us on WhatsApp"
      className={`relative inline-flex h-[58px] w-full max-w-[324px] items-center gap-3 overflow-hidden border border-line px-8 font-sans text-base text-white ${className}`}
    >
      <span className="relative z-10 flex items-center gap-2 transition-colors duration-300">
        <FaWhatsapp className="h-5 w-5" />
        Chat on WhatsApp
      </span>

      <motion.span
        className="relative z-10"
        animate={{ opacity: hovered ? 0 : 1 }}
        transition={{ duration: DUR.hover, ease: EASE }}
      >
        <ArrowUpRight className="h-4 w-4" aria-hidden="true" />
      </motion.span>

      <motion.span
        aria-hidden="true"
        className="absolute inset-2 z-0 origin-left bg-[#25D366]"
        initial={false}
        animate={{ scaleX: hovered ? 1 : 0, scaleY: hovered ? 1 : 0 }}
        transition={{ duration: DUR.hoverBorder, ease: EASE }}
        style={{ transformOrigin: "left center" }}
      />
    </motion.a>
  );
}

export default WhatsappButton;
