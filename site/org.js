/* Kadam Digital Trust's settings for Programme Pulse: who we are and where our centres are.
   Map positions are schematic (a 1000 × 620 sheet), not survey coordinates.
   Kadam Digital Trust is a fictional organisation made up for this prototype. */
window.ORG = {
  name: "Kadam Digital Trust",
  name_mr: "कदम डिजिटल ट्रस्ट",
  programme: "Digital Saathi",
  programme_mr: "डिजिटल साथी",
  place: "Nashik",
  lead: "Meera Kulkarni",
  role: "Programme Lead",
  centres: [
    { name: "Satpur", where: "Satpur basti", x: 190, y: 330, aliases: ["satpur"] },
    { name: "Panchavati", where: "near the Godavari ghats", x: 545, y: 205, aliases: ["panchavati", "panchvati", "pnv"] },
    { name: "Cidco", where: "colony clubhouse", x: 395, y: 440, aliases: ["cidco"] },
    { name: "Deolali", where: "Deolali camp", x: 720, y: 470, aliases: ["deolali", "devlali"] },
    { name: "Ozar", where: "panchayat hall, 20 km out", x: 860, y: 92, aliases: ["ozar"], far: true },
  ],
  // What each centre is expected to send every review
  expected: [
    { key: "enrol", label: "Enrolment", short: "E" },
    { key: "attend", label: "Attendance", short: "A" },
    { key: "checks", label: "Skill checks", short: "S" },
    { key: "chat", label: "WhatsApp", short: "W" },
  ],
};
