#!/usr/bin/env python3
"""Download the chosen Wikimedia Commons images and write a credits manifest.

Every image here is public domain, CC0, CC BY or CC BY-SA. The CC licences
require attribution, so the manifest carries author + licence + source URL and
build.py renders them under each image. Run:  python tools/fetch_images.py
"""

import html
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

API = "https://commons.wikimedia.org/w/api.php"
UA = "VeiledAntiquity-ImageFetch/1.0 (https://veiledantiquity.com; blog illustration)"
OUT = Path(__file__).parent.parent / "static" / "img"
MANIFEST = Path(__file__).parent.parent / "content" / "images.json"

# For files whose Commons author field is not an author at all.
CREDIT_OVERRIDE = {
    "apollonius-of-tyana": "Biblioth\u00e8que nationale de France",
}

# slug -> (Commons file, alt text, caption)
PICKS = {
    "ancient-necromancy": (
        "File:Nekyia Staatliche Antikensammlungen 1494.jpg",
        "A Greek black-figure vase painting of the underworld, with a bearded figure bent forward pushing a large white boulder.",
        "The underworld on an Attic vase. Every ancient account of consulting the dead is working from a picture like this one."),
    "greek-magical-gems": (
        "File:Abraxas I1679.jpg",
        "A carved oval gemstone showing a figure with a rooster's head, holding a shield and whip, with serpents in place of legs.",
        "A magical gem cut with Abraxas. Not one of the medical types, but the same craft, the same workshops, and the same unpronounceable words."),
    "mithraism-seven-grades": (
        "File:36.11-1 Mosaic 1st degree.tif",
        "A black-and-white Roman mosaic panel showing a raven, a small drinking cup and a herald's staff, set in a plain border.",
        "The first rung: Corax, the Raven. A bird, a cup, and Mercury's staff, laid into the floor at Ostia."),
    "ancient-binding-spells-law": (
        "File:Pella leaded tablet (katadesmos) 4th Century.JPG",
        "A thin rectangular sheet of grey lead covered in small scratched Greek letters.",
        "A lead binding tablet from Pella, fourth century BCE. Not a judicial curse itself, but the same cheap technology every courtroom curse used."),
    "evil-eye-ancient-world": (
        "File:Tintinnabulum Pompeii MAN Napoli Inv27840.jpg",
        "A bronze wind chime from Pompeii in the form of a winged phallus, with small bells suspended beneath it on chains.",
        "A tintinnabulum from Pompeii. Hung in a doorway or garden, it caught the light, made noise, and was meant to be funny."),
    "ancient-mystery-cults-guide": (
        "File:Great Eleusinian Relief.jpg",
        "Marble relief showing Demeter handing grain to the boy Triptolemos, with Persephone standing behind him holding a torch.",
        "The Great Eleusinian Relief: Demeter, Triptolemos and Persephone. Around 440&ndash;430 BCE."),
    "eleusinian-mysteries-telesterion": (
        "File:Archaeological Site of Eleusis - Telesterion 03.jpg",
        "The excavated foundations of the Telesterion at Eleusis, a large square hall cut into a rocky hillside.",
        "What remains of the Telesterion &mdash; the hall that held several thousand initiates at once."),
    "eleusinian-kykeon-psychedelic": (
        "File:Votive relief showing Demeter, Persephone and Triptolemos, Eleusis, 4th c BC.jpg",
        "A votive marble relief from Eleusis depicting Demeter, Persephone and Triptolemos with sheaves of grain.",
        "Grain, and the goddesses who controlled it. Votive relief from Eleusis, fourth century BCE."),
    "orphic-gold-tablets": (
        "File:Orphic Gold Tablet (Petelia - British Museum, London).jpg",
        "A small rectangular sheet of gold leaf covered in tiny incised Greek letters, displayed in a museum case.",
        "The Petelia tablet. Instructions for the dead, small enough to fold into a palm."),
    "mithras-tauroctony-decoded": (
        "File:Mithras tauroctony Louvre Ma3441.jpg",
        "A carved marble relief of Mithras in a Phrygian cap kneeling on a bull and stabbing its neck, with a dog, snake and scorpion.",
        "The tauroctony. The same scene appears in almost every mithraeum ever excavated."),
    "villa-of-the-mysteries-frescoes": (
        "File:Roman fresco Villa dei Misteri Pompeii 005.jpg",
        "A wide section of Roman wall painting on a deep red ground, showing near-life-size robed figures standing in a row.",
        "Part of the frieze in Room 5. Twenty-nine figures, and no agreement about what they are doing."),
    "greek-magical-papyri": (
        "File:Graeco-Egyptian Magical Papyrus I; Louvre; Roman Epoch; 30-395 AD;Demotic, Greek,Coptic; Various Recipes; Magical Formulars are written Red.jpg",
        "A fragment of ancient papyrus densely written in Greek and Demotic script, with some lines picked out in red ink.",
        "A working spellbook from Roman Egypt. The instructions are in black; the formulae in red."),
    "ancient-curse-tablets": (
        "File:A metal curse tablet (defixio) with a complaint about the theft of a Vilbia.jpg",
        "A small irregular sheet of grey lead covered in scratched Latin lettering.",
        "A lead curse tablet from Bath, complaining about a theft. Scratched, folded, and thrown into the spring."),
    "sibylline-books-rome": (
        "File:Cumae Cave of the Sibyl AvL.JPG",
        "A long trapezoidal rock-cut corridor at Cumae, lit by openings along one side, receding into darkness.",
        "The corridor at Cumae, long identified with the Sibyl's cave."),
    "damnatio-memoriae": (
        "File:Portrait of family of Septimius Severus - Altes Museum - Berlin - Germany 2017.jpg",
        "A circular painted panel showing the Roman imperial family, with the face of one of the two sons deliberately scraped away.",
        "The Severan Tondo. Geta's face was removed by hand, on his brother's orders."),
    "library-of-alexandria-what-was-lost": (
        "File:The Serapeum of Alexandria (I).jpg",
        "Ruined stone foundations and a tall standing column at the Serapeum site in Alexandria.",
        "The Serapeum of Alexandria. What is left of the daughter library."),
    "oracle-of-the-dead-ephyra": (
        "File:Nekromanteion of Acheron.jpg",
        "Thick polygonal stone walls of a ruined Hellenistic building standing on a low hill.",
        "The building at Mesopotamos. Thick walls, a big cellar, and a granary."),
    "piacenza-liver-etruscan": (
        "File:Piacenza liver.jpg",
        "A bronze model of a sheep's liver, its flat surface divided into many small compartments each carrying an inscription.",
        "The Piacenza Liver. Forty compartments, forty gods, and a map of the sky."),
    "samothrace-great-gods": (
        "File:Nike of Samothrake Louvre Ma2369.jpg",
        "A headless, armless marble statue of a winged woman in wind-blown drapery, standing on the prow of a ship.",
        "The Nike of Samothrace, unearthed in the Sanctuary of the Great Gods in 1863."),
    "bacchanalia-186-bce": (
        "File:Relief with Dancing Maenads-Uffizi.jpg",
        "A marble relief of three women dancing in swirling robes, one of them raising a staff topped with a pine cone.",
        "Dancing maenads, the followers of Bacchus, on a marble relief of the late first century BCE. Now in the Uffizi."),
    "books-augustus-burned": (
        "File:Augustus as Pontifex Maximus or Via Labicana Augustus (8591667948).jpg",
        "A marble statue of a man in a heavy toga with a fold of the cloth drawn up over his head, both forearms broken away, standing against a dark red wall.",
        "Augustus with his head veiled for sacrifice, in the dress of the priesthood he had waited twenty-three years to hold."),
    "liber-linteus": (
        "File:Lanena knjiga (Liber linteus Zagrebiensis).jpg",
        "Long horizontal strips of ancient linen, stained deep red-brown, each carrying rows of small dark Etruscan letters, mounted against a black backing.",
        "The Liber Linteus, reassembled. Every strip here was once wound around a body."),
    "etruscan-language-lost": (
        "File:The Pyrgi tablets.jpg",
        "Three thin rectangular sheets of gold displayed side by side, each crumpled slightly and covered in rows of incised ancient lettering, with small nail holes around their edges.",
        "The Pyrgi Tablets: two in Etruscan, one in Phoenician. The nearest thing to a bilingual, and not near enough."),
    "claudius-etruscan-history": (
        "File:La Table claudienne - Après 48.jpg",
        "A large bronze plaque engraved with two dense columns of Latin capitals, split by a ragged vertical break down the centre and broken away along the top edge.",
        "The Lyon Tablet. Low in the left-hand column Claudius tells the Senate that the Etruscans called the king Rome knew as Servius Tullius by another name: Mastarna."),
    "delphi-pythia": (
        "File:Themis Aigeus Antikensammlung Berlin F2538 n2.jpg",
        "The interior of a Greek red-figure cup: a woman sits on a tall tripod, head bowed over a shallow bowl held in one hand and a laurel sprig in the other, facing a bearded man in a wreath who stands wrapped in his cloak.",
        "A consultation, painted around 440 BCE. The seated figure is usually identified as Themis rather than the Pythia, and it is still the closest thing we have to a contemporary picture of the procedure."),
    "delphi-gases-hypothesis": (
        "File:Temple of Apollo, floor construction, Delphi, Dlfi412.jpg",
        "Looking down into the excavated stone foundations of the temple of Apollo at Delphi: courses of large limestone blocks around a sunken rectangular space, with a wooded hillside beyond.",
        "Under the floor of the temple. This is where the excavators went looking for a chasm, and did not find one."),
    "dream-incubation-asclepius": (
        "File:Votive relief depicting Amphiaraus and a patient (4th cent. B.C.) at the National Archaeological Museum of Athens on 22 July 2018.jpg",
        "A marble votive relief: a bearded god treats the bare shoulder of a standing young man, while to the right the same young man lies asleep on a couch with a large snake stretched over his shoulder.",
        "Incubation in one panel: the treatment, and the dream. Dedicated by a man named Archinos, whose name is cut along the base, at the sanctuary of Amphiaraos at Oropos, not Epidaurus. A different healer, the same procedure."),
    "etruscan-lightning-doctrine": (
        "File:Statue of Tinia with thunderbolt, Fiesole, Umbrian workshop, 425-400 BC, bronze, Villa Giulia - The Etruscans exhibition - California Palace of the Legion of Honor - San Francisco, CA - DSC09377.jpg",
        "A slender nude bronze statuette of a standing male figure, one arm extended holding a forked thunderbolt, the other raised holding a small round object.",
        "Tinia, the Etruscan sky god, with the weapon in his hand. Eight other gods were entitled to throw one, and his worst needed permission."),
    "andania-mysteries-inscription": (
        "File:The archaeological site of Ancient Messene on October 29, 2020.jpg",
        "A wide green valley in Messenia seen from a hillside, with the excavated ruins of ancient Messene laid out among olive groves and mountains beyond.",
        "The Messenian countryside, with ancient Messene in the middle distance. The festival regulated by the stone was held at Andania, elsewhere in this region."),
    "cabeirion-thebes": (
        "File:Mystes Painter - Omphale and Herakles - vine - München AS 3057 - 05.jpg",
        "Detail of a Greek black-figure vase: a seated figure with an exaggerated grotesque face and a patterned headband holds out a small jug and a leafy sprig towards a standing figure with wild spiky hair.",
        "Herakles and Omphale, painted for the sanctuary outside Thebes. The style is the point. These are the heroes of Greek myth, drawn deliberately badly."),
    "sack-of-eleusis-396": (
        "File:Archaeological Site of Eleusis - Telesterion 10.jpg",
        "Large fallen marble blocks, their faces carved with rows of projecting knobs, lying on stone paving at Eleusis with a rock-cut terrace rising behind them.",
        "Fallen blocks at Eleusis. The sanctuary initiated people for roughly two thousand years, and not one of them wrote down what happened in the hall."),
    "cult-of-isis-rome": (
        "File:Marble statue of Isis, the goddess holds a situla and sistrum, ritual implements used in her worship, from 117 until 138 AD, found at Hadrian's Villa (Pantanello), Palazzo Nuovo, Capitoline Museums (12945630725).jpg",
        "A marble statue of the goddess Isis draped in a fringed mantle, holding a sistrum, with a solar disc and serpent on her head.",
        "Isis, sculpted in Rome under Hadrian. She holds her sistrum; Egypt had left the statue in every way but the stone."),
    "numas-buried-books": (
        "File:Numapisocng6371.jpg",
        "Both faces of a Roman silver denarius: on the left a bearded head in profile wearing a diadem inscribed NVMA, on the right the prow of a galley with lettering above and below.",
        "Numa on a denarius struck for Pompey in 49 BCE, his name cut into the diadem. Seven centuries after his supposed reign, a Roman family was still advertising him as an ancestor."),
    "roman-augury-sacred-chickens": (
        "File:C. Minucius C. f. Augurinus Cr242-1.jpg",
        "Both sides of a Roman silver denarius: the helmeted head of Roma, and a column with a robed figure on either side, the right-hand one holding a curved staff.",
        "A Republican denarius of Gaius Minucius Augurinus. The figure on the right holds a lituus, the curved staff that was the augur's badge of office. Not a chicken in sight."),
    "cult-of-cybele-taurobolium": (
        "File:Taurobolic altar with Cybele and Attis (4th cent. A.D.) at the National Archaeological Museum of Athens on 2 January 2020.jpg",
        "A carved marble altar from the fourth century CE showing Cybele enthroned with her hand on the shoulder of Attis, flanked by pine trees.",
        "A taurobolium altar dedicated around 360 CE, showing Cybele and Attis. Set up by a man who had just undergone the very rite Prudentius later wrote up as savage."),
    "apuleius-trial-magic": (
        "File:Theatre of Sabratha, Libya.jpg",
        "The tiered stone seating and reconstructed columned stage building of the Roman theatre at Sabratha, under a blue sky.",
        "The Roman theatre at Sabratha, not far from where Apuleius stood trial for his life before the proconsul in 158 CE."),
    "chariot-race-curse-tablets": (
        "File:The restored Circus Games Mosaic depicting a chariot race in quadrigas, 2nd century AD, from Lugdunum, Musée gallo-romain de Fourvière, Lyon (9191588535).jpg",
        "A Roman mosaic showing four-horse chariots racing around a central barrier, with charioteers in coloured tunics driving them.",
        "A chariot race in quadrigas, laid in mosaic at Lugdunum in the second century CE. The curse tablets named exactly this: the horses, the drivers, and the colours they raced under."),
    "love-spell-doll-louvre": (
        "File:Voodoo doll Louvre E27145a.jpg",
        "A small kneeling clay figure of a bound woman, pierced through with numerous thin needles, photographed against a plain background.",
        "The Louvre doll, third or fourth century CE. Thirteen needles, each one placed where a surviving recipe says to put it."),
    "palladium-rome": (
        "File:Casa del Meandro - Affresco di Cassandra e Aiace (2007).jpg",
        "A Roman wall painting showing a warrior seizing a woman who clings to a small armed statue standing on a pedestal.",
        "Ajax dragging Cassandra from the Palladium, on a wall of the House of the Menander at Pompeii. The small armed figure she is holding is the statue the whole story is about."),
    "libri-acherontici": (
        "File:Hades Persephone Tomb of Orcus II.jpg",
        "An Etruscan tomb fresco of a bearded god and a crowned goddess enthroned side by side, the god holding a long staff.",
        "Aita and Phersipnai, the Etruscan rulers of the dead, painted in the Tomb of Orcus at Tarquinia. This is the court the Books of Acheron were written to petition."),
    "library-pergamon": (
        "File:Statue of Athena Parthenos from the Library of Pergamon, Pergamon Museum Berlin (8404207129).jpg",
        "A marble statue of Athena standing in armour with a shield at her side, her head and much of both arms missing.",
        "The over-life-size Athena found in the room on the Pergamon acropolis that its excavator identified as the library. The identification still rests partly on her."),
    "sortes-praeneste": (
        "File:Mosaïque nilotique, Praeneste, Italie.jpg",
        "A large ancient Roman floor mosaic showing the Nile in flood, crowded with boats, temples, animals and small figures along the banks.",
        "The Nile Mosaic, laid in the lower sanctuary of Fortuna Primigenia at Praeneste in the late second century BCE. The lot oracle operated somewhere in the same complex."),
    "dodona-oracle-lead-tablets": (
        "File:Lead plate, Dodona, inscription is request for divination, late 6th c BC, AM Ioannina, Ioam19.jpg",
        "A small buckled rectangular sheet of grey lead covered in faint scratched Greek letters, displayed on a stand.",
        "A lead strip from Dodona carrying a question for Zeus, late sixth century BCE. More than four thousand like it came out of the sanctuary."),
    "cumaean-sibyl-cave": (
        "File:Antro della Sibilla 4.jpg",
        "A long rock-cut corridor with a tall trapezoidal cross-section narrowing towards a flat ceiling, lit by openings along the left wall.",
        "The gallery on the Cumae acropolis that Amedeo Maiuri named the Cave of the Sibyl in 1932. The keyhole profile is a standard Greek way of cutting a stable tunnel."),
    "oracle-trophonius": (
        "File:Ancient Greece Limestone Votive Relief, 350-325 BC (27880856203).jpg",
        "A carved limestone votive relief showing a bearded seated figure holding a horn, flanked by two snakes rising from the ground, with smaller worshippers to one side.",
        "A votive relief to Trophonius, found near the river Hercyna at Lebadeia, fourth century BCE. The snakes mark him as a power of the earth, the same ground consultants climbed down into."),
    "iobacchi-athens": (
        "File:Decree of Iobacchioi or worshipers of Dionysus concerning the rules of their Association 178 AD.jpg",
        "A tall inscribed marble stele densely covered in small Greek lettering across its full height, photographed against a plain museum wall.",
        "The Iobacchoi inscription, 163 lines on a single marble column. Fines, dues and meeting nights, in the same hand as everything else Greek clubs put on stone."),
    "lykosoura-despoina": (
        "File:CULT STATUES IN THE TEMPLE OF DESPOINA AT LYKOSOURA (2nd cent. B.C.) in the National Archaeological Museum of Athens on 27 March 2018.jpg",
        "Surviving marble heads and drapery fragments from a colossal cult statue group, displayed together in a museum case.",
        "What is left of Damophon's cult group from Lykosoura: the heads of Demeter, Artemis and Anytos, and a fragment of Despoina's robe. No complete body survives for any of the four figures."),
    "ninnion-tablet": (
        "File:NAMA Mystères d'Eleusis.jpg",
        "A painted red clay votive plaque showing a procession of torch-bearing worshippers approaching a seated goddess holding grain.",
        "The Ninnion Tablet, dedicated at Eleusis around 370 BCE. The only surviving ancient image that claims to show the Mysteries in progress."),
    "sabazios-hands": (
        "File:Roman - Hand of Sabazius - Walters 542453.jpg",
        "A bronze right hand cast in a two-fingered gesture of blessing, covered in small relief figures including a pine cone and a coiled snake.",
        "A bronze votive hand of Sabazios, Roman period. The pine cone and snake are two of the animals that turn up on almost every surviving example."),
    "claros-oracle": (
        "File:Temple of Apollo, Klaros - 52877417119.jpg",
        "Rows of fallen and standing marble columns from the ruined Temple of Apollo at Claros, photographed at ground level.",
        "The Temple of Apollo at Claros. The oracle chamber where the prophet worked lies underground, beneath where these columns once stood."),
    "didyma-oracle": (
        "File:Temple of Apollo, Didyma - Adyton.jpg",
        "The roofless inner courtyard of the Temple of Apollo at Didyma, enclosed by high weathered marble walls, with the low foundations of a small shrine in the middle.",
        "The adyton at Didyma, the inner court where the prophetess worked. It was designed to be open to the sky, and the builders' drawings are still etched faintly into these walls."),
    "dice-oracles-anatolia": (
        "File:Lead and bronze astragaloi and dice, Kanellopoulos Museum, 225060.jpg",
        "Four ancient knucklebones cast in bronze and lead, one decorated with a leaf pattern, beside a many-sided die and a cube-shaped die in a museum case.",
        "Knucklebones in lead and bronze, with two other kinds of die, in the Kanellopoulos Museum, Athens. The same objects served for games, gambling and questions to the gods."),
    "sortes-astrampsychi": (
        "File:Papyrus Oxyrhynchus 4944.jpg",
        "A ragged fragment of pale brown papyrus covered in several columns of faded Greek handwriting.",
        "Not the Sortes itself: a third-century fragment of a Trojan War narrative from Oxyrhynchus. Several copies of the Sortes came out of the same rubbish mounds, written in the same century."),
    "anna-perenna-fountain": (
        "File:Finds from the fountain of Anna Perennea in the Museo Nazionale Romano 2014-12-05.jpg",
        "A museum case holding small terracotta oil lamps, scattered bronze coins, two little jugs and dark objects standing in clear cylinders.",
        "Lamps and coins from the cistern of Anna Perenna, now in the Museo Nazionale Romano. Most of the lamps were never lit."),
    "getty-hexameters": (
        "File:Sanctuary Selinunte930.jpg",
        "Low ruined walls of pale stone blocks standing in dry grass and sand under a clear blue sky.",
        "The sanctuary of Demeter Malophoros at Selinunte, where the tablet is thought to have been dug up. Nobody recorded it."),
    "phrygian-confession-inscriptions": (
        "File:Men BritMu020a.jpg",
        "A marble relief of a young god in a pointed cap with a crescent behind his shoulders, holding a staff, one foot resting on a bull's head.",
        "Not a confession stele: a Roman relief of Men, the moon god most of them name, late second century CE. British Museum."),
    "apollonius-of-tyana": (
        "File:Contorniate - Médaillon, Apollonius de Tyane, Rome ou ses alentours - btv1b113438827 (1 of 2).jpg",
        "A worn bronze medallion showing the bust of a bearded man in a laurel wreath, with a Latin legend running round the rim.",
        "A late Roman contorniate medallion naming Apollonius of Tyana, struck centuries after his death. Bibliothèque nationale de France."),
    "astrologers-expelled-rome": (
        "File:Auguste aureus Gallica 22161 revers.jpg",
        "A gold coin showing a Capricorn, a creature with the front of a goat and the tail of a fish, between the words SIGNIS RECEPTIS.",
        "Augustus' sign, Capricorn, on a gold coin struck at Pergamon around 19 BCE. Bibliothèque nationale de France."),
    "annales-maximi": (
        "File:Fasti Consularii (detail) - Sala della Lupa - Palazzo dei Conservatori - Musei Capitolini - Rome 2016 (2).jpg",
        "A marble wall densely carved with columns of Latin names, some letters picked out in red.",
        "Not the pontiffs' board: the Fasti Consulares, Rome's consuls listed year by year, carved under Augustus. Capitoline Museums, Rome."),
    "tages-etruscan-revelation": (
        "File:Bronze Mirror from Tuscania.jpg",
        "A line drawing of the engraved back of an Etruscan bronze mirror: a group of standing figures, one young man bending to examine a liver in his hand while a bearded man leaning on a staff looks on, with the heads of horses along the top.",
        "A drawing of the Tuscania mirror, third century BCE. The young diviner is labelled Pava Tarchies, the older man Avl Tarchunus. Neither is labelled Tages. National Archaeological Museum, Florence."),
    "derveni-papyrus": (
        "File:The Derveni Papyrus.jpg",
        "Twelve charred black fragments of a papyrus roll laid out in two rows on a brightly lit panel in a dark museum case.",
        "Fragments of the Derveni Papyrus in the Archaeological Museum of Thessaloniki. The fire that preserved them burned away the bottom of every column."),
    "oracle-of-siwa": (
        "File:Siwa Oasis, Temple of the Oracle of Amun, Egypt.jpg",
        "Crumbling walls of rubble stone and mud on the hill of Aghurmi in the Siwa Oasis, with palm groves and a salt lake beyond under a clear sky.",
        "Ruins at the temple of the oracle of Amun, on the rock of Aghurmi, Siwa. Alexander went in alone."),
    "sator-square": (
        "File:Rotas square from Cirencester.jpg",
        "Five rows of capital letters scratched into red-painted wall plaster, reading ROTAS, OPERA, TENET, AREPO, SATOR, with a crack running across them.",
        "The word square scratched into Roman wall plaster at Cirencester, found in 1868. It begins with ROTAS, like the examples from Pompeii."),
    "nag-hammadi-library": (
        "File:Nag Hammadi Codex II.jpg",
        "A single page of papyrus covered in neat Coptic letters, with a decorated line and a title in larger script in the middle of the page.",
        "A page of Nag Hammadi Codex II: the end of the Apocryphon of John, then the title and opening of the Gospel of Thomas."),
    "bona-dea-scandal": (
        "File:Statuetta di bona dea, I-II secolo.jpg",
        "A small worn statuette of a seated, veiled woman holding a horn of plenty on one arm and a coiled snake in her other hand.",
        "A statuette of the Bona Dea with her horn of plenty and snake, first or second century CE. Museo Barracco, Rome."),
    "glycon-snake-oracle": (
        "File:Glycon (51644816839).jpg",
        "A white marble statue of a scaly snake coiled in knotted loops on a round base, its neck rising to a head with an animal's muzzle, long flowing hair and a human-looking ear.",
        "The Glykon from Tomis, second century CE, one of twenty-four sculptures found buried together in Constanța in 1962. National History and Archaeology Museum, Constanța."),
    "vestal-virgins-buried-alive": (
        "File:Statue of a Vestal Virgin (49351096302).jpg",
        "A white marble statue of a woman in long draped robes, her head covered by a veil over a headband, her right forearm and left hand broken away.",
        "A senior Vestal, carved in the Severan period and found in the House of the Vestal Virgins in the Roman Forum. The honorific statues there show the women at the height of their standing."),
    "thesmophoria": (
        "File:Piglet carrier Louvre CA86.jpg",
        "A small terracotta figurine of a standing woman in a long pleated dress and mantle, her hair piled high, holding a piglet against her chest.",
        "A woman carrying a piglet for Demeter, a terracotta from Tanagra in Boeotia, about 400&ndash;350 BCE. Not Athenian, but figures like her turn up wherever Demeter was worshipped. Louvre."),
    "chaldean-oracles": (
        "File:Column of Marcus Aurelius - detail2.jpg",
        "A weathered marble relief spiralling round a column: a huge bearded figure with outspread arms and wings, water streaming down from him in vertical lines over Roman soldiers and fallen enemies below.",
        "The rain miracle on the Column of Marcus Aurelius in Rome, about 180&ndash;193 CE. The Suda credits the storm to Julian the Theurgist. Cassius Dio credits an Egyptian magician."),
    "hippasus-pythagorean-secret": (
        "File:Tavole Palatine (Metaponto).jpg",
        "Two rows of weathered Doric columns standing in a grassy field under a blue sky, the remains of a Greek temple with no roof or upper structure left.",
        "The Tavole Palatine, the temple of Hera outside Metapontum, sixth century BCE. It was already standing in the city Aristotle names as Hippasus' home."),
    "atargatis-syrian-goddess": (
        "File:Relief of Atargatis and Hadad from Dura-Europos.tif",
        "A small worn limestone relief of two figures side by side, a seated goddess flanked by lions and a bearded god with a bull beside him, a tall standard rising between them.",
        "Atargatis between her lions and Hadad with his bull, the standard between them, from the temple of Atargatis at Dura-Europos, second or third century CE. Yale University Art Gallery."),
    "rex-nemorensis": (
        "File:P. Accoleius Lariscolus Cr486-1.jpg",
        "Both sides of a worn silver Roman coin: on the left a woman's head in profile, on the right three standing female figures side by side, joined by a beam across their shoulders, with trees rising behind them.",
        "A denarius of P. Accoleius Lariscolus, 43 BCE. The reverse shows the triple cult statue of Diana of Nemi standing in her grove; the head on the front may be Diana or Acca Larentia."),
    "lapis-niger": (
        "File:20160425 100 Roma - Foro Romano - Lapis Niger - View from Palatino (26454006170).jpg",
        "A view down the length of the Roman Forum from the Palatine Hill: ruined column bases on grass and paving, three tall columns in the foreground, and in the distance a triumphal arch with a low white canopy beside it.",
        "The Roman Forum from the Palatine. The low white canopy beside the Arch of Septimius Severus, at the far end, shelters the black paving of the Lapis Niger in the Comitium."),
    "sibylline-oracles": (
        "File:04 2022 Roma (Arco di Trionfo di Tito- Bassorilievi) FO228685 bis Photo by Paolo Villa.jpg",
        "A weathered marble relief inside a Roman arch: a procession of men in wreaths carrying a large seven-branched lampstand and other objects on poles, beneath a coffered vault.",
        "Spoils from the Temple in Jerusalem, including the menorah, carried in Titus' triumph of 71 CE. Relief on the Arch of Titus in Rome, built after 81 CE."),
    "jupiter-dolichenus": (
        "File:Jupiter Dolichenus Louvre AO7446.jpg",
        "A white marble statuette of a bearded god in a Phrygian cap and Roman armour, standing on the back of a bull, with a short Greek inscription cut into the base.",
        "Jupiter Dolichenus in the Louvre: the soldier's armour, the eastern cap, and the bull he is almost never shown without."),
    "pharmakos-scapegoat": (
        "File:Most south and west point of Lefkada island, near Apollo temple, pic6.JPG",
        "Pale limestone cliffs dropping straight into deep blue sea at the southern tip of the island of Lefkada, with green scrub on the headland above.",
        "The cliffs at Cape Lefkatas, below the site of Apollo's temple. Strabo says a condemned man was thrown from here each year, with birds tied to him to break the fall."),
    "herculaneum-scrolls": (
        "File:Heruclaneum Papyrus 1521 f001r, British Library 01.jpg",
        "A blackened, flattened strip of carbonised papyrus mounted on paper inside a wooden frame labelled Papyrus 1521, with handwritten notes in ink around it.",
        "Herculaneum papyrus 1521 in the British Library, opened in the Naples papyrus workshop and sent to England. This is what a successful unrolling looked like."),
    "artemidorus-dream-book": (
        "File:Bronze head of Hypnos (god of sleep), 1st - 2nd century AD, copy of a Hellenistic original, found at Civitella d'Arno (near Perugia, Italy), British Museum, London (15104634374).jpg",
        "A bronze head of a young man with curly hair, a single bird's wing sprouting from his right temple, displayed in a museum case.",
        "Hypnos, the god of sleep, with a wing at his temple. Roman bronze of the first or second century CE, found at Civitella d'Arno, now in the British Museum: the same age as Artemidorus' book."),
    "secret-gospel-of-mark": (
        "File:Aerial view of Mar Saba 01.jpg",
        "An aerial view of a walled monastery of pale stone buildings and domes built down the side of a steep, dry desert gorge.",
        "Mar Saba in the Kidron valley east of Bethlehem, founded in the fifth century. Morton Smith said he found the letter in its tower library in 1958."),
    "carmen-arvale": (
        "File:Casa dei Vettii - Larario.jpg",
        "A painted household shrine set into a yellow wall, with two columns and a pediment framing a figure in a toga between two dancing youths raising drinking horns, above a coiled painted snake.",
        "The household shrine in the House of the Vettii at Pompeii: the genius of the house between two dancing Lares. The Arval hymn's first words call on the Lares for help."),
    "mount-lykaion-zeus": (
        "File:Altar of Zeus at Mount Lykaion, Lyka15.jpg",
        "Weathered white stone blocks lying in dry grass on a mountain slope, with a wide view over hills and a plain far below.",
        "Ancient blocks high on Mount Lykaion, with Arcadia spread out below. Pausanias said most of the Peloponnese could be seen from the altar of Zeus."),
    "corpus-hermeticum": (
        "File:Thoth-baboon-British-Museum.jpg",
        "A massive seated baboon carved from pale brown quartzite, with its paws resting on its knees, in a museum gallery.",
        "Thoth as a baboon, quartzite, about 1400 BCE, now in the British Museum. The Greeks of Egypt called him Hermes, and the Hermetic books speak in his name."),
    "serapeum-alexandria": (
        "File:Serapis Pio-Clementino Inv689 n2.jpg",
        "A white marble bust of a bearded, curly-haired god wearing a tall cylindrical basket on his head.",
        "Serapis with the grain basket on his head: a Roman marble copy of the type made famous by the cult statue at Alexandria. Vatican Museums."),
    "sortes-vergilianae": (
        "File:Vergilius Vaticanus (Vat. lat. 3225), fol 52r - wm removed.jpg",
        "A late Roman manuscript painting in a red border: a woman and a warrior holding a golden branch stand by a small tiled building, while pale naked figures wrestle, walk and rest beside horses and a chariot in a meadow.",
        "Aeneas, holding the golden bough, comes with the Sibyl to the Elysian Fields: the Vatican Virgil, a manuscript of the fourth or fifth century. Hadrian's lines come from the next pages of Book 6."),
    "lindow-man": (
        "File:Lindow Man.jpg",
        "The dark brown, flattened body of a man preserved in peat, lying on his side on a bed of peat in a museum display case.",
        "Lindow Man in the British Museum. The peat dissolved much of his bone but kept his skin, hair, beard and last meal."),
    "pyrgi-tablets": (
        "File:The Pyrgi tablets.jpg",
        "Three crumpled rectangular sheets of gold side by side, covered in lines of small incised letters, with nail holes punched around their edges.",
        "The Pyrgi tablets, about 500 BCE: the Phoenician sheet on the left, the two Etruscan sheets beside it. Photographed on loan to an exhibition in Bologna; their home is the Villa Giulia in Rome."),
    "london-mithraeum": (
        "File:Phrygian cap Walbrook Mithraeum in Londinium.jpg",
        "A white marble head of a curly-haired young man in a soft pointed cap, with a visible break across the neck.",
        "The head of Mithras found at Walbrook in September 1954, joined to the neck that was cut through before burial. London Museum."),
    "amphiareion-oropos": (
        "File:Remains of the altar at the Sanctuary of Ampiaraos in Oropos on July 24, 2020.jpg",
        "Low courses of weathered stone blocks, the remains of a large altar, among pine trees in a wooded valley.",
        "The great altar of the Amphiareion. Men slept in the part of the dormitory to the east of it, women to the west."),
    "gospel-of-judas": (
        "File:Codex Tchacos p33.jpg",
        "A brown, torn papyrus page with holes and ragged edges, covered in lines of neat Coptic handwriting.",
        "Codex Tchacos, page 33: the opening of the Gospel of Judas, in Coptic."),
    "bath-curse-tablets": (
        "File:Roman baths 2014 58.jpg",
        "A nearly square sheet of dull grey metal with a notch in one side, creased by four horizontal folds and covered in faint scratched writing.",
        "A curse tablet from the sacred spring at Bath, about a stolen cloak and bathing tunic. The creases show how it was folded before it went in."),
    "porta-maggiore-basilica": (
        "File:The Apse of the Basilica 02.jpg",
        "A curved plaster apse with low white reliefs of figures above a stormy sea, and below them a winged Victory holding out a wreath.",
        "The apse of the underground basilica. The veiled woman stepping down at the right is usually identified as Sappho, with Victory on the wall below."),
    "ephesia-grammata": (
        "File:The Artemis of Ephesus.jpg",
        "A white marble statue of a goddess with a tall crown, rows of egg-shaped ornaments across her chest and a tight skirt carved with animals.",
        "Artemis of Ephesus, a marble copy of the second century CE. One ancient scholar said the letters were written on her feet, belt and crown."),
}


def api(params):
    params["format"] = "json"
    req = urllib.request.Request(
        API + "?" + urllib.parse.urlencode(params), headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


def strip_html(s):
    return html.unescape(re.sub(r"<[^>]+>", "", s or "")).strip()


def clean_credit(s):
    """One tidy line. Commons often wraps an unknown author in hidden markup that
    comes back doubled ("Unknown authorUnknown author"), and some museum uploads
    put a whole catalogue entry in the author field."""
    s = strip_html(s).split("\n")[0].strip()
    s = re.sub(r"^(.{4,}?)\1$", r"\1", s)
    return re.sub(r"\s+", " ", s)


def main():
    OUT.mkdir(parents=True, exist_ok=True)

    # MERGE, never replace. optimise_images / modern_images / make_share_images
    # each add derived keys (card, avif, avif_700, share) to this same file.
    # Starting from an empty dict silently strips them, and nothing downstream
    # errors — the pages just quietly stop referencing AVIF and share cards.
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8")) if MANIFEST.exists() else {}

    for slug, (title, alt, caption) in PICKS.items():
        d = api({"action": "query", "titles": title, "prop": "imageinfo",
                 "iiprop": "url|size|extmetadata", "iiurlwidth": "1500"})
        pages = d.get("query", {}).get("pages", {})
        page = next(iter(pages.values()))
        if "imageinfo" not in page:
            print(f"  MISSING  {slug}: {title}")
            continue

        ii = page["imageinfo"][0]
        meta = ii.get("extmetadata", {})
        url = ii.get("thumburl") or ii["url"]

        dest = OUT / f"{slug}.jpg"
        if dest.exists() and dest.stat().st_size > 10_000:
            print(f"  have {slug:38} {dest.stat().st_size//1024:>5} KB  (skipped)")
        else:
            # Wikimedia rate-limits bulk downloads; back off and retry politely.
            for attempt in range(5):
                try:
                    req = urllib.request.Request(url, headers={"User-Agent": UA})
                    with urllib.request.urlopen(req, timeout=120) as r:
                        dest.write_bytes(r.read())
                    break
                except urllib.error.HTTPError as e:
                    if e.code != 429 or attempt == 4:
                        raise
                    wait = 15 * (attempt + 1)
                    print(f"  429 on {slug}; waiting {wait}s")
                    time.sleep(wait)
            time.sleep(2)

        manifest.setdefault(slug, {}).update({
            "file": f"/static/img/{slug}.jpg",
            "alt": alt,
            "caption": caption,
            "credit": CREDIT_OVERRIDE.get(slug) or clean_credit(meta.get("Artist", {}).get("value", "")) or "Unknown",
            "licence": strip_html(meta.get("LicenseShortName", {}).get("value", "")) or "see source",
            "source": ii.get("descriptionurl", ""),
            "width": ii.get("thumbwidth") or ii.get("width"),
            "height": ii.get("thumbheight") or ii.get("height"),
        })
        print(f"  ok   {slug:38} [{manifest[slug]['licence']}]")

    MANIFEST.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    total = sum((OUT / f"{s}.jpg").stat().st_size for s in manifest) // 1024
    print(f"\n  {len(manifest)} images, {total} KB total -> static/img/")


if __name__ == "__main__":
    main()
