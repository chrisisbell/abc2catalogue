#! /usr/bin/env python3
'''
Created on 09 June 2026

@author: Chris Isbell

@copyright:  2026 Chris Isbell. All rights reserved.

@license:    Apache

Licensed under the Apache License, Version 2.0 (the "License");
you may not use this file except in compliance with the License.
You may obtain a copy of the License at

    http://www.apache.org/licenses/LICENSE-2.0

Unless required by applicable law or agreed to in writing, software
distributed under the License is distributed on an "AS IS" BASIS,
WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
See the License for the specific language governing permissions and
limitations under the License.
'''

import sys
import os
import re
from argparse import ArgumentParser, Namespace
from argparse import RawDescriptionHelpFormatter
from pathlib import Path
import csv

__version__ = '0.1'
__date__ = '2026-06-09'
__updated__ = '2026-06-09'
DEBUG = 1

keymatch = re.compile(r"(\A[A-G][#b]?)\s*([a-z]{0,3}).*$")
keylist = {"maj":"", "m":"minor", "min":"minor", "dor":"dorian", "mix": "mixolydian", "phr": "phrygian", "lyd": "lydian", "loc":"locrian"}


def tidyKey(keystr: str) -> str:
    elements = keymatch.split(keystr.strip())
    elements = [x for x in elements if x.strip()]   # remove empty elements
    if len(elements) == 0:
        return "none"
    elif len(elements) == 1:
        return elements[0]
    else:
        mode = elements[1].lower()

    return (elements[0] + " " + keylist.get(mode, "????")).strip()


def singleFile(path: Path, collection: str, outcsv: csv.writer):
    '''
    Parse a single ABC file, extract the first title and all keys, and
    write these to the output CSV file.
    '''
    fname = path.name
    title = ""
    rhythms: set = set()
    keys: set = set()
    xcount = 0
    with path.open() as f:
        for line in f:
            if line.startswith("T:") and title == "":
                title = line.removeprefix("T:").strip()
            elif line.startswith("K:"):
                key = tidyKey(line.removeprefix("K:").strip())
                keys.add(key)       # Sets ignore duplicates
            elif line.startswith("R:"):
                rhythms.add(line.removeprefix("R:").strip().lower())
            
    # ABC file has been read - generate output
    outcsv.writerow([collection, title, ', '.join(keys), ",".join(rhythms), fname])


def main(argv=None): # IGNORE:C0111
    '''Command line options.'''
    if argv is None:
        argv: list[str] = sys.argv
    else:
        sys.argv.extend(argv)

    program_name: str = os.path.basename(sys.argv[0])
    program_version: str = "v%s" % __version__
    program_build_date: str = str(__updated__)
    program_version_message: str = '%%(prog)s %s (%s)' % (program_version, program_build_date)
    program_shortdesc: str = "Produces a .CSV file with titles and keys from directories containing ABC Notation files"
    program_license: str = '''%s

  Created by Chris Isbell on %s.
  Copyright 2026 Chris Isbell. All rights reserved.

  Licensed under the Apache License 2.0
  http://www.apache.org/licenses/LICENSE-2.0

  Distributed on an "AS IS" basis without warranties
  or conditions of any kind, either express or implied.

USAGE
''' % (program_shortdesc, str(__date__))

    try:
        # Setup argument parser
        argparser = ArgumentParser(description=program_license) #, formatter_class=RawDescriptionHelpFormatter)
        argparser.add_argument('-v', '--version', action='version', version=program_version_message)
        argparser.add_argument('-o', '--output', required=True,  help="path to output file")
        argparser.add_argument('-n', '--number-collections', type=int, help="Add number prexix to collection. If is followed by a number (e.g.-n1) to specify the first number to use")
        argparser.add_argument('-k', '--max-file-size-kb', type=float, default=-1.0, help="Maximum file size in K bytes. Larger files will be skipped")
        argparser.add_argument(dest="paths", nargs='*', help="paths to the ABC file directories [default: %(default)s]", metavar="Produce tunes catalogue from input directories")

        # Process arguments
        args = argparser.parse_args()

        maxsize: float = args.max_file_size_kb
        if (maxsize < 0.0) or (maxsize > float(4 * 1024 * 1024)):
            maxsize = -1.0                                              # Silently ignore invalid values
        
        collectionNo: int = 0
        addCollectionNumbers = not(args.number_collections is None)     # Get the collection previx option parameters
        if addCollectionNumbers:
            collectionNo = args.number_collections - 1                  # Incremented at the begining of the loop

        with open(Path(args.output).expanduser(), 'w', newline='') as csvfile:
            csvw=csv.writer(csvfile, dialect='excel-tab')
            csvw.writerow(["Collection", "Title", "Keys", "Rhythm", "File"])     # Header row
            for inp in args.paths:
                p = Path(Path(inp).expanduser())

                if p.is_dir():
                    #Generate collection name from parent directory name
                    collection = str(p.parts[-1]).removesuffix("(ABC)").strip().replace("_s", "'s")
                    if addCollectionNumbers:
                        collectionNo += 1
                        collection = "%d. %s"%(collectionNo, collection)
                    
                    for f in sorted(p.glob('*.abc', case_sensitive=False)):
                        fn = f.expanduser()
                        if maxsize > 0:
                            size: int = float(f.stat().st_size)/1024.0      # Throw out filea that are too large
                            if size > maxsize:
                                sys.stderr.write(program_name + ": oversized file ignored " + str(fn) + "\n")
                                continue
                        singleFile(fn, collection, csvw)
                else:
                    sys.stderr.write("Not a directory - ignored:" + str(p) + "\n")
    except KeyboardInterrupt:
        ### handle keyboard interrupt ###
        return 1
    except Exception as e:
        if DEBUG :
            raise(e)
        indent = len(program_name) * " "
        sys.stderr.write(program_name + ": " + str(e) + "\n")
        sys.stderr.write(indent + "  for help use --help\n")
        return 2
    # Successful exit
    return 0

if __name__ == '__main__':
    sys.exit(main())

