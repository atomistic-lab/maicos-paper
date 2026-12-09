.PHONY: all pdfs main supplement figures nomarks appendsi arxiv clean

manuscript_name=manuscript
supplement_name=supplemental_info

LATEXMK=latexmk -pdf -pdflatex="pdflatex -interaction=nonstopmode"

# typing 'make' will invoke the first target entry in the makefile
# (the all one in this case)
all: figures pdfs

# Main text and SI reference each other via xr-hyper (prefixes main- and si-),
# so each needs the .aux of the other. Building both twice resolves all
# cross-document references; latexmk tracks the external .aux files and
# only reruns pdflatex when they changed.
# si-labels.tex holds the SI labels for the build with the SI appended (see
# appendsi), which cannot use xr because arXiv deletes .aux files.
pdfs:
	for pass in 1 2; do \
		(cd manuscript && ${LATEXMK} ${manuscript_name}) && \
		(cd si && ${LATEXMK} ${supplement_name}) && \
		grep '^\\newlabel{[^}]*}{{' si/${supplement_name}.aux > manuscript/si-labels.tex \
		|| exit 1; \
	done

figures:
	cd analysis && set -e && for nb in $$(ls plot*ipynb); do ipython -c "%run $$nb"; done

main: manuscript/${manuscript_name}.tex
	cd manuscript && ${LATEXMK} ${manuscript_name}

supplement: si/${supplement_name}.tex
	cd si && ${LATEXMK} ${supplement_name}

# Same documents without review marks (\task, \note, \chkerr, ...), built as
# manuscript-nomarks.pdf and supplemental_info-nomarks.pdf
nomarks: pdfs
	cd manuscript && latexmk -pdf -interaction=nonstopmode -jobname=${manuscript_name}-nomarks -usepretex='\def\hidemarks{}' ${manuscript_name}
	cd si && latexmk -pdf -interaction=nonstopmode -jobname=${supplement_name}-nomarks -usepretex='\def\hidemarks{}' ${supplement_name}

# Manuscript with the SI PDF appended after the references, as for arXiv,
# built as manuscript-appendsi.pdf
appendsi: pdfs
	cd manuscript && latexmk -pdf -interaction=nonstopmode -jobname=${manuscript_name}-appendsi -usepretex='\def\withsi{}' ${manuscript_name}

# arXiv upload: flat source folder arxiv/src/ (no review marks, comments stripped,
# SI PDF appended), packed as arxiv/arxiv.tar.gz and test-compiled like arXiv
# (pdflatex only) into arxiv/manuscript.pdf; abstract for the form in
# arxiv/abstract.txt. See scripts/arxiv_bundle.py.
arxiv: nomarks
	python3 scripts/arxiv_bundle.py

clean:
	rm manuscript/figures/water*.pdf
	rm -rf arxiv
	cd manuscript && latexmk -CA && latexmk -CA -jobname=${manuscript_name}-nomarks ${manuscript_name} \
		&& latexmk -CA -jobname=${manuscript_name}-appendsi ${manuscript_name} && rm -f si-labels.tex
	cd si && latexmk -CA && latexmk -CA -jobname=${supplement_name}-nomarks ${supplement_name}
