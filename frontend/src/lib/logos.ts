/**
 * Maps employer/contributor names to company domains for logo fetching.
 * Logo URL: https://logo.clearbit.com/{domain} or Google favicons as fallback.
 */

const EMPLOYER_TO_DOMAIN: Record<string, string> = {
  // Tech
  "GOOGLE": "google.com",
  "ALPHABET": "abc.xyz",
  "MICROSOFT": "microsoft.com",
  "APPLE": "apple.com",
  "AMAZON": "amazon.com",
  "META": "meta.com",
  "FACEBOOK": "meta.com",
  "NVIDIA": "nvidia.com",
  "INTEL": "intel.com",
  "ORACLE": "oracle.com",
  "SALESFORCE": "salesforce.com",
  "ADOBE": "adobe.com",
  "IBM": "ibm.com",
  "CISCO": "cisco.com",
  "PALANTIR": "palantir.com",
  "UBER": "uber.com",
  "AIRBNB": "airbnb.com",
  "COINBASE": "coinbase.com",
  "STRIPE": "stripe.com",
  "ANDREESSEN HOROWITZ": "a16z.com",
  "UNISWAP": "uniswap.org",

  // Finance
  "GOLDMAN SACHS": "goldmansachs.com",
  "JP MORGAN": "jpmorgan.com",
  "JPMORGAN": "jpmorgan.com",
  "MORGAN STANLEY": "morganstanley.com",
  "BLACKSTONE": "blackstone.com",
  "BLACKROCK": "blackrock.com",
  "CITADEL": "citadel.com",
  "CITADEL INVESTMENT GROUP": "citadel.com",
  "APOLLO GLOBAL": "apollo.com",
  "CHARLES SCHWAB": "schwab.com",
  "FIDELITY": "fidelity.com",
  "BANK OF AMERICA": "bankofamerica.com",
  "WELLS FARGO": "wellsfargo.com",
  "CITIGROUP": "citigroup.com",
  "OAKTREE CAPITAL": "oaktreecapital.com",
  "AQR CAPITAL": "aqr.com",
  "KKR": "kkr.com",
  "CARLYLE": "carlyle.com",
  "LSV ASSET": "lsvasset.com",

  // Defense
  "LOCKHEED": "lockheedmartin.com",
  "LOCKHEED MARTIN": "lockheedmartin.com",
  "RAYTHEON": "rtx.com",
  "NORTHROP GRUMMAN": "northropgrumman.com",
  "BOEING": "boeing.com",
  "GENERAL DYNAMICS": "gd.com",
  "GENERAL ATOMICS": "ga.com",
  "L3HARRIS": "l3harris.com",
  "BAE SYSTEMS": "baesystems.com",
  "LEIDOS": "leidos.com",
  "BOOZ ALLEN": "boozallen.com",

  // Health / Pharma
  "PFIZER": "pfizer.com",
  "JOHNSON & JOHNSON": "jnj.com",
  "ABBVIE": "abbvie.com",
  "MERCK": "merck.com",
  "AMGEN": "amgen.com",
  "GILEAD": "gilead.com",
  "MODERNA": "modernatx.com",
  "ELI LILLY": "lilly.com",
  "UNITEDHEALTH": "unitedhealthgroup.com",
  "KAISER": "kaiserpermanente.org",
  "MASS GENERAL": "massgeneral.org",

  // Energy
  "EXXON": "exxonmobil.com",
  "CHEVRON": "chevron.com",
  "SHELL": "shell.com",
  "BP": "bp.com",
  "HALLIBURTON": "halliburton.com",
  "KOCH": "kochind.com",

  // Media / Telecom
  "DISNEY": "thewaltdisneycompany.com",
  "COMCAST": "comcastcorporation.com",
  "AT&T": "att.com",
  "VERIZON": "verizon.com",
  "NETFLIX": "netflix.com",

  // Law
  "KIRKLAND & ELLIS": "kirkland.com",
  "SKADDEN": "skadden.com",
  "LATHAM & WATKINS": "lw.com",
  "JONES DAY": "jonesday.com",
  "DLA PIPER": "dlapiper.com",
  "AKIN GUMP": "akingump.com",
  "LIEFF CABRASER": "lieffcabraser.com",
  "GREENBERG TRAURIG": "gtlaw.com",
  "BGR GROUP": "bfrgroup.com",

  // Retail / Consumer
  "WALMART": "walmart.com",
  "COSTCO": "costco.com",
  "HOME DEPOT": "homedepot.com",
  "ULINE": "uline.com",

  // Other
  "STARKEY HEARING": "starkey.com",
  "FISHER INVESTMENTS": "fisherinvestments.com",
};

/**
 * Get a logo URL for an employer name. Returns null if no mapping found.
 */
export function getLogoUrl(employer: string): string | null {
  const upper = employer.toUpperCase().trim();

  // Exact match
  if (EMPLOYER_TO_DOMAIN[upper]) {
    return `https://logo.clearbit.com/${EMPLOYER_TO_DOMAIN[upper]}`;
  }

  // Partial match -- check if employer contains any key
  for (const [key, domain] of Object.entries(EMPLOYER_TO_DOMAIN)) {
    if (upper.includes(key)) {
      return `https://logo.clearbit.com/${domain}`;
    }
  }

  return null;
}

/**
 * Get a fallback favicon URL using Google's service.
 */
export function getFaviconUrl(domain: string): string {
  return `https://www.google.com/s2/favicons?domain=${domain}&sz=64`;
}
