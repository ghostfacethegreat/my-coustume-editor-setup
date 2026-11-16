.PHONY: test python typescript go vet shell build clean

test: python typescript go vet shell

python:
	python3 -m unittest discover -s tests -v

typescript:
	npm --prefix toolkit install --include=dev --no-audit --no-fund --progress=false
	npm --prefix toolkit test

go:
	go test ./...

vet:
	go vet ./...

shell:
	bash -n install.sh uninstall.sh scripts/test.sh scripts/publish.sh

build:
	npm --prefix toolkit run build
	go build -o ./bin/editor-doctor ./cmd/editor-doctor

clean:
	rm -rf toolkit/node_modules toolkit/dist ./bin/editor-doctor
