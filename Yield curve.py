#!/usr/bin/env python3
import requests
from lxml import etree
import datetime
import uuid

ATOM_NS = "http://www.w3.org/2005/Atom"
NSMAP = {None: ATOM_NS}

def fetch_xml(url):
    resp = requests.get(url)
    resp.raise_for_status()
    return resp.content

def parse_treasury(xml_bytes):
    # parse the source XML from Treasury
    return etree.fromstring(xml_bytes)

def treasury_to_atom(src_root, atom_title="Treasury Par Yield Curve Rates", atom_id=None):
    # create atom feed
    feed = etree.Element("feed", nsmap=NSMAP)
    feed.set("{http://www.w3.org/XML/1998/namespace}lang", "en")

    # metadata
    title = etree.SubElement(feed, "title")
    title.text = atom_title

    updated = etree.SubElement(feed, "updated")
    updated.text = datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")

    if atom_id is None:
        atom_id = "urn:uuid:" + str(uuid.uuid4())
    id_elem = etree.SubElement(feed, "id")
    id_elem.text = atom_id

    # create one entry per data record in source
    # You need to inspect the source XML structure to adapt below:
    # For example, let's assume the treasury XML uses <record> or <daily> elements.
    # Adjust the tag name and namespaces accordingly.

    # Example: suppose each day is under <daily> (without namespace)
    for rec in src_root.findall(".//daily"):
        entry = etree.SubElement(feed, "entry")

        # ID for the entry (e.g. date-based)
        dt = rec.findtext("date")
        entry_id = etree.SubElement(entry, "id")
        entry_id.text = f"urn:uuid:{uuid.uuid5(uuid.NAMESPACE_URL, dt)}"

        # Title
        entry_title = etree.SubElement(entry, "title")
        entry_title.text = dt

        # Updated (we can set it to the date)
        entry_updated = etree.SubElement(entry, "updated")
        entry_updated.text = dt + "T00:00:00Z"

        # Summary or content: embed the rest of the yield data
        content = etree.SubElement(entry, "content")
        content.set("type", "xml")

        # Build an XML fragment with yields
        yields = etree.Element("yields")
        for child in rec:
            # copy each yield rate as subelement
            # e.g. <2yr>, <5yr>, etc.
            tag = child.tag  # may want to sanitize
            el = etree.SubElement(yields, tag)
            el.text = child.text
        content.append(yields)

    return feed

def write_atom(feed_elem, path):
    tree = etree.ElementTree(feed_elem)
    tree.write(path, xml_declaration=True, encoding="utf-8", pretty_print=True)

if __name__ == "__main__":
    url = "https://home.treasury.gov/resource-center/data-chart-center/interest-rates/daily-treasury-rate-archives/par-yield-curve-rates-1990-2022.xml"
    xml_bytes = fetch_xml(url)
    src = parse_treasury(xml_bytes)
    feed = treasury_to_atom(src)
    write_atom(feed, "treasury_par_yield.atom.xml")
    print("Written Atom feed to treasury_par_yield.atom.xml")
    