#!/usr/bin/env python3
"""Render a validated audit into a self-contained, switchable HTML report."""
from __future__ import annotations

import argparse
import html
import json
import random
import re
import stat
import sys
import tempfile
from pathlib import Path

import report_lint as lint

TEMPLATES = lint.SKILL_DIR / 'templates'
THEMES = {'aurora': 'dark', 'classic': 'light', 'obsidian': 'dark', 'swiss': 'light',
          'atlas': 'light', 'brief': 'light'}
TOKEN = re.compile(r'<!-- each (\w+) -->(.*?)<!-- end \1 -->|\[\[(\w+)\]\]', re.S)
CHINESE = {
    'full': '全量', 'incremental': '增量', 'architecture': '架构', 'security': '安全',
    'stability': '稳定性', 'performance': '性能', 'testing': '测试', 'maintainability': '可维护性',
    'design': '设计', 'release': '发布', 'documentation': '文档', 'observability': '可观测性',
    'configuration': '配置', 'data-integrity': '数据完整性', 'privacy': '隐私',
    'accessibility': '无障碍', 'supply-chain': '供应链', 'cost': '成本', 'ai-safety': 'AI 安全',
    'fallback': '降级处理', 'testing-authenticity': '测试真实性', 'type-safety': '类型安全',
    'frontend-state': '前端状态', 'backend-api': '后端 API', 'dependency-weight': '依赖体积',
    'code-consistency': '代码一致性', 'comment-coverage': '注释覆盖', 'concurrency': '并发',
    'High': '高', 'Medium': '中', 'Low': '低', 'Not assessed': '未评估',
}


def fill(template, values):
    """Expand only trusted template blocks. Insert each value once as escaped text."""
    def replace(match):
        group, body, field = match.groups()
        if group:
            return '\n'.join(fill(body, values | row) for row in values[group])
        return html.escape(str(values[field]), quote=True)

    return TOKEN.sub(replace, template)


def anchor(identifier):
    # Preserve familiar #finding-F1 links and encode arbitrary identifiers injectively.
    if re.fullmatch(r'[A-Za-z0-9_.-]+', identifier):
        return identifier
    return '~' + identifier.encode().hex()


def view(report, theme):
    metadata = report['metadata']
    language = metadata.get('reportLanguage', 'en')
    locale = 'zh' if language.lower().startswith(('zh', 'chinese', '中文', '简体', '繁體')) else 'en'
    labels = json.loads((TEMPLATES / 'report-labels.json').read_text(encoding='utf-8'))
    values = {key: pair[locale] for key, pair in labels.items()}

    def translate(text):
        return CHINESE.get(text, text) if locale == 'zh' else text

    project = report['projectMap']
    scope = [metadata['commitHash'] or values['NO_COMMIT'], metadata.get('scope')]
    values.update(
        LAYOUT=theme, MODE=THEMES[theme], themes=[dict(key=k, title=k.title(), mode=v) for k, v in THEMES.items()],
        LANGUAGE_TAG=language if re.fullmatch(r'[a-zA-Z]{2,3}(-[a-zA-Z0-9]+)*', language) else locale,
        PROJECT=metadata['project'], DATE=metadata['date'], REVIEWER=metadata['reviewer'],
        MODES=' · '.join(map(translate, metadata['auditModes'])), scope=' · '.join(filter(None, scope)),
        summary=report['executiveSummary']['text'], structure=project['structure'],
        components='\n'.join(project['keyComponents']) or values['NONE'],
        riskAreas='\n'.join(project['riskAreas']) or values['NONE'],
        footer=' · '.join([metadata['project'], metadata['date'], metadata['reviewer']]),
        principles=[dict(label=values['PRINCIPLES'], text=report['principles'])] if report.get('principles') else [],
    )
    stats = report['findingStatistics']
    for row in [*stats['bySeverity'], dict(stats['total'], severity='Total')]:
        for field in ('count', 'confirmed', 'suspected'):
            values[f"{row['severity']}_{field}".upper()] = row[field]

    dashboard = report['scoreDashboard']
    overall = dashboard['overall']
    values['overall'] = values['UNRATED'] if overall['score'] is None else f"{overall['score']:.1f}"
    values['grade'] = overall['grade'] or ''
    weights = dashboard.get('intelligentWeights')
    values['AGGREGATION_POLICY'] = weights['reasoning'] if weights else values['MEAN']
    values['scores'] = []
    for row in dashboard['dimensions']:
        score = row['score']
        note = [translate(row['coverageConfidence']), row['justification']]
        if weights and score is not None:
            note.append(f"{weights['weights'][row['name']] / sum(weights['weights'].values()):.1%}")
        values['scores'].append(dict(
            SCORE_DIMENSION=translate(row['name'].lower()) if locale == 'zh' else row['name'],
            SCORE_PERCENT=(score or 0) * 10, SCORE='—' if score is None else str(score),
            GRADE=row['grade'] or '', JUSTIFICATION_AND_COVERAGE=' · '.join(note),
        ))

    findings = {item['id']: item for item in report['detailedFindings']}
    values['findings'] = []
    for item in findings.values():
        evidence = item['evidence']
        location = evidence['file']
        if 'lineNumbers' in evidence:
            location += ':' + evidence['lineNumbers']
        location += f" · {evidence['functionOrModule']}\n{evidence['relevantBehavior']}"
        extras = [dict(label=values[label], text=item[key]) for key, label in
                  [('failureTrigger', 'TRIGGER'), ('betterLongTermFix', 'LONG_TERM')] if key in item]
        values['findings'].append(dict(item, anchor=anchor(item['id']), location=location, extras=extras,
                                       SEVERITY_CLASS=item['severity'].lower(), category=translate(item['category'])))
    values['EMPTY_FINDINGS'] = '' if findings else values['NO_FINDINGS']
    for group, rows in [('risks', report['topRisks']), ('wins', report['quickWins']),
                        ('fixes', sorted(report['fixOrder'], key=lambda row: row['priority']))]:
        values[group] = []
        for row in rows:
            item = findings[row['findingId']]
            values[group].append(dict(row, anchor=anchor(item['id']), title=row.get('title', item['title'])))
        values['EMPTY_' + group.upper()] = '' if rows else values['NONE']

    coverage = {row['dimension']: row for row in report['coverageMatrix']}
    sections = report['dimensionSections']
    values['dimensions'] = []
    values['coverage'] = []
    for key in dict.fromkeys([*coverage, *sections]):
        section = sections.get(key, {})
        row = coverage.get(key)
        label = translate(key)
        section_id = key if key in lint.FULL_SECTION_IDS else 'extra-' + anchor(key)
        limits = ''
        if row:
            level = translate(row['coverage'])
            limits = f"{level} · {row['exclusions']}"
            values['coverage'].append(dict(row, id=section_id, label=label, coverage=level))
        values['dimensions'].append(dict(
            id=section_id, label=label, limits=limits, summary=section.get('summary', ''),
            references=[item for item in values['findings'] if item['category'].lower() == label.lower()],
            checks=[dict(check=check) for check in section.get('verifiedChecks', [])],
        ))
    return values


def render(text, theme='aurora', modes=None):
    report = json.loads(text, object_pairs_hook=lint.reject_duplicates, parse_constant=lint.reject_constant)
    issues = []
    lint.validate_report(report, modes, issues, derive=True)
    if lint.PLACEHOLDER.search(json.dumps(report, ensure_ascii=False)):
        issues.append('Unreplaced template placeholder')
    if issues:
        raise ValueError('\n'.join(issues))
    template = (TEMPLATES / 'audit-report.html').read_text(encoding='utf-8')
    page = fill(template, view(report, theme))
    page = '\n'.join(line.rstrip() for line in page.split('\n'))
    lint.lint_html(page, ','.join(report['metadata']['auditModes']), issues)
    lint.lint_secrets(page, issues)
    if lint.PLACEHOLDER.search(page):
        issues.append('Unreplaced template placeholder')
    if issues:
        raise ValueError('\n'.join(issues))
    return page


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('-o', '--output', type=Path, required=True)
    parser.add_argument('--theme', choices=[*THEMES, 'legacy', 'random'], default='aurora')
    parser.add_argument('--modes', help='Require these comma-separated audit modes')
    args = parser.parse_args(argv)
    theme = 'classic' if args.theme == 'legacy' else args.theme
    if theme == 'random':
        theme = random.choice(list(THEMES))
    target = args.output
    if target.suffix.lower() not in {'.html', '.htm'} or args.source.resolve() == target.resolve():
        parser.error('Choose a separate .html output path')
    try:
        page = render(args.source.read_text(encoding='utf-8'), theme, args.modes)
        with tempfile.NamedTemporaryFile(dir=target.parent, delete=False) as temp:
            path = Path(temp.name)
        try:
            path.write_text(page, encoding='utf-8')
            if target.is_file() and not target.is_symlink():
                path.chmod(stat.S_IMODE(target.stat().st_mode) & 0o777)
            path.replace(target)
        finally:
            path.unlink(missing_ok=True)
    except (ValueError, OSError) as exc:
        print(f'Render failed: {exc}', file=sys.stderr)
        return 1
    print(f'{target} ({theme})')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
