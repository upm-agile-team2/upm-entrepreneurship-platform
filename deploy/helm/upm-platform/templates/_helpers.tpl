{{- define "upm-platform.name" -}}
{{- default .Chart.Name .Values.nameOverride | trunc 63 | trimSuffix "-" }}
{{- end }}

{{- define "upm-platform.fullname" -}}
{{- if .Values.fullnameOverride }}
{{- .Values.fullnameOverride | trunc 63 | trimSuffix "-" }}
{{- else }}
{{- $name := default .Chart.Name .Values.nameOverride }}
{{- if contains $name .Release.Name }}
{{- .Release.Name | trunc 63 | trimSuffix "-" }}
{{- else }}
{{- printf "%s-%s" .Release.Name $name | trunc 63 | trimSuffix "-" }}
{{- end }}
{{- end }}
{{- end }}

{{- define "upm-platform.chart" -}}
{{- printf "%s-%s" .Chart.Name .Chart.Version | replace "+" "_" | trunc 63 | trimSuffix "-" }}
{{- end }}

{{- define "upm-platform.labels" -}}
helm.sh/chart: {{ include "upm-platform.chart" . }}
app.kubernetes.io/name: {{ include "upm-platform.name" . }}
app.kubernetes.io/instance: {{ .Release.Name }}
app.kubernetes.io/version: {{ .Values.image.tag | default .Chart.AppVersion | quote }}
app.kubernetes.io/managed-by: {{ .Release.Service }}
{{- end }}

{{- define "upm-platform.selectorLabels" -}}
app.kubernetes.io/name: {{ include "upm-platform.name" . }}
app.kubernetes.io/instance: {{ .Release.Name }}
{{- end }}

{{- define "upm-platform.webSelectorLabels" -}}
{{ include "upm-platform.selectorLabels" . }}
app.kubernetes.io/component: web
{{- end }}

{{- define "upm-platform.postgresqlSelectorLabels" -}}
{{ include "upm-platform.selectorLabels" . }}
app.kubernetes.io/component: postgresql
{{- end }}

{{- define "upm-platform.image" -}}
{{- printf "%s:%s" .Values.image.repository (.Values.image.tag | default .Chart.AppVersion) }}
{{- end }}

{{- define "upm-platform.secretName" -}}
{{- .Values.existingSecret | default (include "upm-platform.fullname" .) }}
{{- end }}

{{- define "upm-platform.postgresqlHost" -}}
{{- printf "%s-postgresql" (include "upm-platform.fullname" .) | trunc 63 | trimSuffix "-" }}
{{- end }}

{{/* Bundled PostgreSQL password: values, else the one already stored, else a new random one. */}}
{{- define "upm-platform.postgresqlPassword" -}}
{{- if .Values.postgresql.auth.password }}
{{- .Values.postgresql.auth.password }}
{{- else }}
{{- $existing := lookup "v1" "Secret" .Release.Namespace (include "upm-platform.fullname" .) }}
{{- if and $existing (index $existing.data "POSTGRES_PASSWORD") }}
{{- index $existing.data "POSTGRES_PASSWORD" | b64dec }}
{{- else }}
{{- randAlphaNum 24 }}
{{- end }}
{{- end }}
{{- end }}

{{- define "upm-platform.allowedHosts" -}}
{{- $fullname := include "upm-platform.fullname" . }}
{{- $hosts := list "localhost" "127.0.0.1" $fullname (printf "%s.%s" $fullname .Release.Namespace) (printf "%s.%s.svc" $fullname .Release.Namespace) }}
{{- if and .Values.ingress.enabled .Values.ingress.host }}
{{- $hosts = append $hosts .Values.ingress.host }}
{{- end }}
{{- concat $hosts .Values.django.allowedHosts | uniq | join "," }}
{{- end }}

{{- define "upm-platform.csrfTrustedOrigins" -}}
{{- $origins := list }}
{{- if and .Values.ingress.enabled .Values.ingress.host }}
{{- $scheme := ternary "https" "http" .Values.ingress.tls.enabled }}
{{- $origins = append $origins (printf "%s://%s" $scheme .Values.ingress.host) }}
{{- end }}
{{- concat $origins .Values.django.csrfTrustedOrigins | uniq | join "," }}
{{- end }}
