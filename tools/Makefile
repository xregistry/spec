all: docker models ocicheck
	@# Catch regenerated and new artifacts, including nested working-draft schemas.
	@untracked=$$(git ls-files --others --exclude-standard -- ':(glob)**/schemas/**') && \
		test -z "$$untracked" && \
		git diff --name-status --exit-code -- ':(glob)**/schemas/**' > /dev/null || \
		( echo "schema files have been updated, make sure you commit them" ; \
		  exit 1 )
	@echo "All good!"

verify: spellcheck ticks badhrefs tabcheck errorcheck hrefs \
	samplescheck testpython links website makeschema

spellcheck:
	@echo "Checking for spelling mistakes:"
	tools/spellcheck `find . -name \*.md`
	@echo

tabcheck:
	@echo "Checking for tabs and extra spaces:"
	tools/tabcheck `find . -name "*.md" -o -name "*.json"`
	@echo

ticks:
	@echo "Checking for uneven back-ticks:"
	@(! grep '^[^`]*`[^`]*$$' `find . -name \*.md`)
	@echo

badhrefs:
	@echo "Checking for hrefs that have /#:"
	@(! grep -e '/#' -r --include="*.md")
	@echo

errorcheck:
	@echo "Validating the errors in the specs:"
	tools/errorcheck core/spec.md core/model.md core/http.md
	@echo

samplescheck:
	@echo "Check for too verbose samples:"
	tools/samplescheck */model.json workingdrafts/models/*/model.json \
		*/samples/*json */samples/*/*json \
		workingdrafts/models/*/samples/*.json
	@echo

hrefs:
	@if which go > /dev/null ; then \
	  echo "Verifying links in our docs:" ; \
	  GO111MODULE=off go run tools/verify.go --test . ; \
	else \
	  echo "Skipping golang href checking, golang not found" ; \
	fi

loadpython:
	@echo "Loading python deps:"
	@python -m pip install -qq -r tools/requirements.txt

testpython: loadpython
	@echo "Testing our python tools:"
	@python -m pytest

ocicheck: loadpython
	@echo "Checking the OCI registry round trip:"
	@bash tools/ocicheck

links: loadpython
	@echo "Verifying links in our docs:"
	@python tools/verify.py .
	@echo

models:
	@echo "Regen the sample:"
	@# Note this will use a local 'xr' if available so that local build/test
	@# of 'xr' can be done
	@if which xr > /dev/null ; then \
	  echo Using local xr to regen sample-model-full.json ; \
	  xr model verify core/sample-model.json --full-model | \
		jq 'del(.groups.dirs.resources.files.attributes.fileproxyurl)' \
		> core/sample-model-full.json ; \
	else \
	  echo Using ghcr.io/xregistry/xr to regen sample-model-full.json && \
	  docker run -t -v $$PWD:/xreg -w /xreg --entrypoint /bin/sh \
		ghcr.io/xregistry/xr -c "/xr model verify core/sample-model.json \
		--full-model" | \
		jq 'del(.groups.dirs.resources.files.attributes.fileproxyurl)' \
		> core/sample-model-full.json ; \
	fi
	@echo
	@echo "Verifying the models are valid"
	tools/modelscheck
	@echo

website:
	@echo "If available, verify the website generation code works too:"
	@if test -f `readlink -f .`/../xregistry.io/tools/buildsite ; then \
	  XR_SPEC=`pwd -P` `pwd -P`/../xregistry.io/tools/buildsite && \
	    rm -rf xreg ; \
	else \
	  echo "> Website dir (../xregistry.io) can't be found" ; \
	fi
	@echo

makeschema: loadpython
	@echo "Rebuilding the schemas..."
	@python tools/schema-generator.py --type json-schema --schema-id https://xregistry.io/xreg/xregistryspecs/schema-v1/schemas/document-schema.json --output schema/schemas/document-schema.json schema/model.json
	@python tools/schema-generator.py --type json-structure --schema-id https://xregistry.io/xreg/xregistryspecs/schema-v1/schemas/document-schema.struct.json --schema-name SchemaRegistryDocument --output schema/schemas/document-schema.struct.json schema/model.json
	@python tools/schema-generator.py --type avro-schema --output schema/schemas/document-schema.avsc schema/model.json
	@python tools/schema-generator.py --type openapi --output schema/schemas/openapi.json schema/model.json
	@python tools/schema-generator.py --type json-schema --schema-id https://xregistry.io/xreg/xregistryspecs/message-v1/schemas/document-schema.json --output message/schemas/document-schema.json message/model.json
	@python tools/schema-generator.py --type json-structure --schema-id https://xregistry.io/xreg/xregistryspecs/message-v1/schemas/document-schema.struct.json --schema-name MessageRegistryDocument --output message/schemas/document-schema.struct.json message/model.json
	@python tools/schema-generator.py --type avro-schema --output message/schemas/document-schema.avsc message/model.json
	@python tools/schema-generator.py --type openapi --output message/schemas/openapi.json message/model.json
	@python tools/schema-generator.py --type json-schema --schema-id https://xregistry.io/xreg/xregistryspecs/endpoint-v1/schemas/document-schema.json --output endpoint/schemas/document-schema.json endpoint/model.json
	@python tools/schema-generator.py --type json-structure --schema-id https://xregistry.io/xreg/xregistryspecs/endpoint-v1/schemas/document-schema.struct.json --schema-name EndpointRegistryDocument --output endpoint/schemas/document-schema.struct.json endpoint/model.json
	@python tools/schema-generator.py --type avro-schema --output endpoint/schemas/document-schema.avsc endpoint/model.json
	@python tools/schema-generator.py --type openapi --output endpoint/schemas/openapi.json endpoint/model.json
	@python tools/schema-generator.py --type json-schema --schema-id https://xregistry.io/xreg/xregistryspecs/cloudevents-v1/schemas/document-schema.json --output cloudevents/schemas/document-schema.json endpoint/model.json message/model.json schema/model.json
	@python tools/schema-generator.py --type json-structure --schema-id https://xregistry.io/xreg/xregistryspecs/cloudevents-v1/schemas/document-schema.struct.json --schema-name CloudEventsRegistryDocument --output cloudevents/schemas/document-schema.struct.json endpoint/model.json message/model.json schema/model.json
	@python tools/schema-generator.py --type avro-schema --output cloudevents/schemas/document-schema.avsc endpoint/model.json message/model.json schema/model.json
	@python tools/schema-generator.py --type openapi --output cloudevents/schemas/openapi.json endpoint/model.json message/model.json schema/model.json
	@python workingdrafts/tools/generate_schemas.py
	@echo

docker:
	@# The container runs as root, but the mounted checkout is owned by the host user.
	@# Limit Git's ownership exception to this checkout and container invocation.
	@docker run -t -v $(PWD):/tmp/spec -w /tmp/spec \
	    -e GIT_CONFIG_COUNT=1 -e GIT_CONFIG_KEY_0=safe.directory \
	    -e GIT_CONFIG_VALUE_0=/tmp/spec python:3.11 \
	    make -f tools/Makefile verify
