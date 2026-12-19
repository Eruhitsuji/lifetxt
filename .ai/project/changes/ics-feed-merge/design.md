# Feed text merge

The merge checks each existing and incoming event's ID against the feed name and original UID, and requires the ICS source marker. Mixed or unrecognized content is rejected. Matching entries are replaced, new entries appended, and missing IDs reported without canceling their events.

Identity markers prevent accidental mixing. They do not authenticate the file or its owner. The caller must establish ownership before any future write.
