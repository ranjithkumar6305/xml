from lxml import etree
from logger import logger
import os

class XMLGenerator:
    def __init__(self, metadata=None):
        # Match the refined complex template: <book xmlns:xsi="..." xmlns:mml="..." xmlns:xlink="..." xmlns:xi="..." xmlns:ali="..." xsi:noNamespaceSchemaLocation="..." xml:lang="en">
        ns_map = {
            'xsi': "http://www.w3.org/2001/XMLSchema-instance",
            'mml': "http://www.w3.org/1998/Math/MathML",
            'xlink': "http://www.w3.org/1999/xlink",
            'xi': "http://www.w3.org/2001/XInclude",
            'ali': "http://www.niso.org/schemas/ali/1.0/"
        }
        self.root = etree.Element("book", nsmap=ns_map)
        self.root.set("{http://www.w3.org/2001/XMLSchema-instance}noNamespaceSchemaLocation", "https://jats.nlm.nih.gov/extensions/bits/2.1/xsd/BITS-book2-1.xsd")
        self.root.set("{http://www.w3.org/XML/1998/namespace}lang", "en")
        
        # Match <book-meta>
        self.book_meta = etree.SubElement(self.root, "book-meta")
        
        if metadata:
            # DOI: <book-id book-id-type="doi">
            if metadata.get("doi"):
                book_id = etree.SubElement(self.book_meta, "book-id", {"book-id-type": "doi"})
                book_id.text = metadata["doi"]
            
            # BISAC: <subj-group subj-group-type="bisac">
            if metadata.get("bisac_code"):
                subj_group = etree.SubElement(self.book_meta, "subj-group", {"subj-group-type": "bisac"})
                compound = etree.SubElement(subj_group, "compound-subject")
                etree.SubElement(compound, "compound-subject-part", {"content-type": "code"}).text = metadata["bisac_code"]
                etree.SubElement(compound, "compound-subject-part", {"content-type": "text"}).text = metadata["bisac_text"]

            # Title Group: <book-title-group><book-title><subtitle>
            title_group = etree.SubElement(self.book_meta, "book-title-group")
            title_elem = etree.SubElement(title_group, "book-title")
            title_elem.text = str(metadata.get("title", "Untitled"))
            if metadata.get("subtitle"):
                subtitle = etree.SubElement(title_group, "subtitle")
                subtitle.text = metadata["subtitle"]
            
            # Contributors: <contrib-group><contrib><name><surname><given-names>
            contrib_group = etree.SubElement(self.book_meta, "contrib-group")
            contrib = etree.SubElement(contrib_group, "contrib", {"contrib-type": "author"})
            name_elem = etree.SubElement(contrib, "name")
            surname = etree.SubElement(name_elem, "surname")
            surname.text = str(metadata.get("surname", "Unknown"))
            given_names = etree.SubElement(name_elem, "given-names")
            given_names.text = str(metadata.get("given_names", "Author"))
            
            # Bio with ID and named-content
            bio = etree.SubElement(contrib, "bio", {"id": "bio1", "content-type": "author"})
            p_bio = etree.SubElement(bio, "p")
            named_content = etree.SubElement(p_bio, "named-content", {"content-type": "bio-name"})
            named_content.text = metadata.get("author")
            named_content.tail = f" is the author of {metadata.get('title')}."

            # Pub Date: <pub-date><year>
            import datetime
            pub_date = etree.SubElement(self.book_meta, "pub-date")
            year_elem = etree.SubElement(pub_date, "year")
            year_elem.text = str(metadata.get("year") or datetime.datetime.now().year)
            
            # ISBNs: <isbn publication-format="...">
            isbns = metadata.get("isbn", [])
            for isbn_v in isbns:
                isbn_elem = etree.SubElement(self.book_meta, "isbn", {"publication-format": isbn_v.get("format", "print")})
                isbn_elem.text = isbn_v.get("value")
            
            # Publisher: <publisher><publisher-name>
            publisher = etree.SubElement(self.book_meta, "publisher")
            pub_name = etree.SubElement(publisher, "publisher-name")
            pub_name.text = str(metadata.get("publisher", "Unknown Publisher"))
            
            # Edition
            ed = etree.SubElement(self.book_meta, "edition")
            ed.text = str(metadata.get("edition", "1"))
            
            # Permissions
            permissions = etree.SubElement(self.book_meta, "permissions")
            copy_stmt = etree.SubElement(permissions, "copyright-statement")
            copy_stmt.text = f"© {year_elem.text} {metadata.get('author')}"
            etree.SubElement(permissions, "copyright-year").text = year_elem.text
            etree.SubElement(permissions, "copyright-holder").text = str(metadata.get("author"))

            # Abstract (Multi-paragraph)
            if metadata.get("abstract"):
                abstract = etree.SubElement(self.book_meta, "abstract", {"abstract-type": "blurb"})
                for abs_p in metadata["abstract"]:
                    p = etree.SubElement(abstract, "p")
                    p.text = abs_p

            # Keywords
            if metadata.get("keywords"):
                kwd_group = etree.SubElement(self.book_meta, "kwd-group", {"kwd-group-type": "catchwords"})
                for kw in metadata["keywords"]:
                    etree.SubElement(kwd_group, "kwd").text = kw

            # Counts: <counts><book-fig-count>...
            counts = etree.SubElement(self.book_meta, "counts")
            etree.SubElement(counts, "book-fig-count", count=str(metadata.get("fig_count", 0)))
            etree.SubElement(counts, "book-table-count", count=str(metadata.get("table_count", 0)))
            etree.SubElement(counts, "book-equation-count", count="0")
            etree.SubElement(counts, "book-ref-count", count=str(metadata.get("ref_count", 0)))
            etree.SubElement(counts, "book-page-count", count=str(metadata.get("pages", 0)))
            
            # Notes: <notes notes-type="imprint-page">
            if metadata.get("imprint_notes"):
                imprint_notes = etree.SubElement(self.book_meta, "notes", {"notes-type": "imprint-page"})
                for note in metadata["imprint_notes"]:
                    sec = etree.SubElement(imprint_notes, "sec", {"sec-type": "imprint-publication-data"})
                    etree.SubElement(sec, "p").text = note
            
            # Supplier Note
            supplier = etree.SubElement(self.book_meta, "notes", {"notes-type": "supplier"})
            etree.SubElement(supplier, "p").text = "PDFToXML Pro"

        # Match <front-matter> and <book-body>
        self.front_matter = etree.SubElement(self.root, "front-matter")
        # Metadata notes inside front-matter as seen in template
        fm_notes = etree.SubElement(self.front_matter, "notes", {"notes-type": "metadata"})
        obj_id = etree.SubElement(fm_notes, "object-id", {"pub-id-type": "doi"})
        obj_id_val = metadata.get("doi", "") if metadata else ""
        obj_id.text = f"{obj_id_val}-fm" if obj_id_val else "fm"

        self.book_body = etree.SubElement(self.root, "book-body")
        
        # Track current section (FM-part or Body-part)
        self.fm_body = None
        self.body_content = None

    @staticmethod
    def _clean_text(text):
        """Removes characters that are illegal in XML."""
        if not text:
            return ""
        illegal_chars = [(0, 8), (11, 12), (14, 31), (127, 127)]
        cleaned = text
        for start, end in illegal_chars:
            for char_code in range(start, end + 1):
                cleaned = cleaned.replace(chr(char_code), "")
        return cleaned

    def add_page(self, page_number, text, is_front_matter=False):
        """Adds content following the refined BITS hierarchy."""
        cleaned_text = self._clean_text(text)
        
        if is_front_matter:
            if self.fm_body is None:
                # <front-matter-part book-part-type="chapter" id="fm-chapter1">
                fm_part = etree.SubElement(self.front_matter, "front-matter-part", {"book-part-type": "chapter", "id": "fm-chapter1"})
                meta = etree.SubElement(fm_part, "book-part-meta")
                title_group = etree.SubElement(meta, "title-group")
                title = etree.SubElement(title_group, "title")
                title.text = "Front Matter Content"
                self.fm_body = etree.SubElement(fm_part, "named-book-part-body")
            
            p = etree.SubElement(self.fm_body, "p")
            target = etree.SubElement(p, "target", {"target-type": "page", "id": f"page_{page_number}"})
            target.text = str(page_number)
            target.tail = " " + cleaned_text
        else:
            if self.body_content is None:
                # <book-part book-part-type="chapter" id="chapter1">
                body_part = etree.SubElement(self.book_body, "book-part", {"book-part-type": "chapter", "id": "chapter_1"})
                meta = etree.SubElement(body_part, "book-part-meta")
                title_group = etree.SubElement(meta, "title-group")
                title = etree.SubElement(title_group, "title")
                title.text = "Main Body Content"
                self.body_content = etree.SubElement(body_part, "body")

            p = etree.SubElement(self.body_content, "p")
            target = etree.SubElement(p, "target", {"target-type": "page", "id": f"page_{page_number}"})
            target.text = str(page_number)
            target.tail = " " + cleaned_text

    def get_xml_string(self):
        """Returns the XML as a pretty-printed string."""
        return etree.tostring(self.root, encoding='utf-8', xml_declaration=True, pretty_print=True).decode('utf-8')

    def save_xml(self, file_path):
        """Saves the XML to a file."""
        try:
            with open(file_path, "wb") as f:
                f.write(etree.tostring(self.root, encoding='utf-8', xml_declaration=True, pretty_print=True))
            logger.info(f"Successfully saved XML to {file_path}")
        except Exception as e:
            logger.error(f"Failed to save XML: {e}")
            raise e
