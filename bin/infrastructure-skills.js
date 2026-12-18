#!/usr/bin/env node
'use strict';

const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');

const packageJson = require('../package.json');
const PACKAGE_ROOT = path.resolve(__dirname, '..');
const SKILLS_ROOT = path.join(PACKAGE_ROOT, 'skills');
const SCRIPTS_ROOT = path.join(PACKAGE_ROOT, 'scripts');
const MARKER = '.infrastructure_skills_n_scripts.json';
const ALL_AGENTS = ['claude-code', 'codex'];
const AGENT_PATHS = {
  'claude-code': ['.claude', 'skills'],
  codex: ['.agents', 'skills'],
};

const HELP = `Usage: npx infrastructure_skills_n_scripts [options]

Install the repository's skills as Agent Skills-compatible packages.
No subcommand is required; the default is to install all skills.

Options:
  -g, --global            Install under the user's home directory instead of ./
      --project           Install in the current project (default)
  -a, --agent NAME        claude-code, codex, or all (default: both)
  -s, --skill NAME        Skill name or glob; repeatable, comma lists accepted
      --category NAME     Limit to a category such as security or diagnostics
      --list              List available skills without installing
      --dry-run           Show intended changes without writing files
      --force             Overwrite a destination skill directory not created by this installer
      --uninstall         Remove previously installed copies (marker checked)
  -h, --help              Show this help
  -v, --version           Show the package version

Defaults:
  global:   ~/.claude/skills and ~/.agents/skills
  project:  .claude/skills and .agents/skills in the current directory

The installer copies helpers to:
  global:   $XDG_DATA_HOME/infrastructure_skills_n_scripts/scripts (or ~/.local/share/...)
  project:  .infrastructure_skills_n_scripts/scripts
and rewrites the skills' helper paths to that absolute location.

Examples:
  npx infrastructure_skills_n_scripts -g
  npx infrastructure_skills_n_scripts --agent claude-code --category security -g
  npx infrastructure_skills_n_scripts --skill sshd-change-safety --dry-run
  npx infrastructure_skills_n_scripts --uninstall -g
`;

class UsageError extends Error {}

function parseArgs(argv) {
  const options = {
    scope: 'project',
    agents: [],
    skills: [],
    categories: [],
    list: false,
    dryRun: false,
    force: false,
    uninstall: false,
    help: false,
    version: false,
  };
  const splitList = (value) => value.split(',').map((item) => item.trim()).filter(Boolean);
  const needValue = (args, index, name) => {
    if (index + 1 >= args.length) throw new UsageError(`${name} needs a value`);
    return args[index + 1];
  };
  for (let index = 0; index < argv.length; index += 1) {
    const arg = argv[index];
    if (arg === '-g' || arg === '--global') {
      options.scope = 'global';
    } else if (arg === '--project') {
      options.scope = 'project';
    } else if (arg === '--list') {
      options.list = true;
    } else if (arg === '--dry-run') {
      options.dryRun = true;
    } else if (arg === '--force') {
      options.force = true;
    } else if (arg === '--uninstall') {
      options.uninstall = true;
    } else if (arg === '--all') {
      options.skills = [];
      options.categories = [];
    } else if (arg === '-h' || arg === '--help') {
      options.help = true;
    } else if (arg === '-v' || arg === '--version') {
      options.version = true;
    } else if (arg === '--agent' || arg === '-a') {
      options.agents.push(...splitList(needValue(argv, index, arg)));
      index += 1;
    } else if (arg.startsWith('--agent=')) {
      options.agents.push(...splitList(arg.slice('--agent='.length)));
    } else if (arg === '--skill' || arg === '-s') {
      options.skills.push(...splitList(needValue(argv, index, arg)));
      index += 1;
    } else if (arg.startsWith('--skill=')) {
      options.skills.push(...splitList(arg.slice('--skill='.length)));
    } else if (arg === '--category') {
      options.categories.push(...splitList(needValue(argv, index, arg)));
      index += 1;
    } else if (arg.startsWith('--category=')) {
      options.categories.push(...splitList(arg.slice('--category='.length)));
    } else if (arg === '-y' || arg === '--yes') {
      // Non-interactive by design; accepted for npx habits.
    } else if (arg === '--') {
      if (index + 1 < argv.length) throw new UsageError(`unexpected argument: ${argv[index + 1]}`);
    } else {
      throw new UsageError(`unknown option: ${arg}`);
    }
  }
  if (options.agents.length === 0 || options.agents.includes('all')) {
    options.agents = [...ALL_AGENTS];
  }
  for (const agent of options.agents) {
    if (!(agent in AGENT_PATHS)) throw new UsageError(`unknown agent: ${agent}`);
  }
  options.agents = [...new Set(options.agents)];
  return options;
}

function parseFrontmatter(text) {
  const match = text.match(/^---\r?\n([\s\S]*?)\r?\n---(?:\r?\n|$)/);
  if (!match) throw new Error('skill file has no YAML frontmatter');
  const result = {};
  for (const line of match[1].split(/\r?\n/)) {
    const separator = line.indexOf(':');
    if (separator < 1) continue;
    const key = line.slice(0, separator).trim();
    let value = line.slice(separator + 1).trim();
    if ((value.startsWith('"') && value.endsWith('"')) || (value.startsWith("'") && value.endsWith("'"))) {
      value = value.slice(1, -1);
    }
    result[key] = value;
  }
  return result;
}

function walkMarkdown(directory) {
  const files = [];
  for (const entry of fs.readdirSync(directory, { withFileTypes: true })) {
    const full = path.join(directory, entry.name);
    if (entry.isDirectory()) files.push(...walkMarkdown(full));
    else if (entry.isFile() && entry.name.endsWith('.md')) files.push(full);
  }
  return files.sort();
}

function loadSkills() {
  const seen = new Set();
  const skills = [];
  for (const file of walkMarkdown(SKILLS_ROOT)) {
    if (path.basename(file) === 'README.md') continue;
    const text = fs.readFileSync(file, 'utf8');
    const frontmatter = parseFrontmatter(text);
    if (!frontmatter.name || !frontmatter.description) {
      throw new Error(`${path.relative(PACKAGE_ROOT, file)} needs name and description`);
    }
    if (!/^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(frontmatter.name)) {
      throw new Error(`invalid skill name in ${file}: ${frontmatter.name}`);
    }
    if (frontmatter.name !== path.basename(file, '.md')) {
      throw new Error(`${path.relative(PACKAGE_ROOT, file)} must be named ${frontmatter.name}.md`);
    }
    if (seen.has(frontmatter.name)) throw new Error(`duplicate skill: ${frontmatter.name}`);
    seen.add(frontmatter.name);
    const relative = path.relative(SKILLS_ROOT, file).split(path.sep);
    skills.push({
      name: frontmatter.name,
      description: frontmatter.description,
      category: relative.length > 1 ? relative[0] : 'general',
      sourceFile: file,
      text,
    });
  }
  return skills;
}

function globMatches(value, pattern) {
  if (pattern === '*') return true;
  const regex = new RegExp(`^${pattern.replace(/[.+^${}()|[\]\\]/g, '\\$&').replace(/\*/g, '.*')}$`);
  return regex.test(value) || regex.test(value.toLowerCase());
}

function selectSkills(skills, options) {
  return skills.filter((skill) => {
    if (options.categories.length && !options.categories.some((item) => item.toLowerCase() === skill.category.toLowerCase())) return false;
    if (options.skills.length && !options.skills.some((pattern) => globMatches(skill.name, pattern))) return false;
    return true;
  });
}

function baseForScope(scope) {
  return scope === 'global' ? os.homedir() : process.cwd();
}

function targetRoot(agent, scope) {
  return path.join(baseForScope(scope), ...AGENT_PATHS[agent]);
}

function supportRoot(scope) {
  if (scope === 'global') {
    const dataHome = process.env.XDG_DATA_HOME || path.join(os.homedir(), '.local', 'share');
    return path.join(dataHome, 'infrastructure_skills_n_scripts');
  }
  return path.join(process.cwd(), '.infrastructure_skills_n_scripts');
}

function posixPath(value) {
  return value.split(path.sep).join('/');
}

function renderSkill(skill, helperRoot) {
  return skill.text.split('scripts/').join(`${posixPath(helperRoot)}/scripts/`);
}

function markerPath(destination) {
  return path.join(destination, MARKER);
}

function readMarker(destination) {
  try {
    const marker = JSON.parse(fs.readFileSync(markerPath(destination), 'utf8'));
    return marker.package === packageJson.name ? marker : null;
  } catch {
    return null;
  }
}

function installedSkills(root) {
  if (!fs.existsSync(root)) return [];
  return fs.readdirSync(root, { withFileTypes: true })
    .filter((entry) => entry.isDirectory())
    .map((entry) => ({ name: entry.name, dir: path.join(root, entry.name), marker: readMarker(path.join(root, entry.name)) }))
    .filter((item) => item.marker !== null);
}

function ensureScripts(helperRoot) {
  if (!fs.existsSync(SCRIPTS_ROOT)) throw new Error(`missing packaged scripts directory: ${SCRIPTS_ROOT}`);
  const destination = path.join(helperRoot, 'scripts');
  fs.mkdirSync(helperRoot, { recursive: true });
  fs.cpSync(SCRIPTS_ROOT, destination, { recursive: true, force: true });
  return destination;
}

function install(options) {
  const skills = selectSkills(loadSkills(), options);
  if (skills.length === 0) {
    console.error('No skills matched the requested filters.');
    return 1;
  }
  const helperRoot = supportRoot(options.scope);
  const plan = [];
  for (const skill of skills) {
    for (const agent of options.agents) {
      plan.push({ skill, agent, target: path.join(targetRoot(agent, options.scope), skill.name) });
    }
  }

  const conflicts = plan.filter(({ target }) => {
    if (!fs.existsSync(target)) return false;
    if (!fs.existsSync(markerPath(target))) return !options.force;
    return false;
  });
  if (conflicts.length) {
    for (const { target } of conflicts) console.error(`Conflict: ${target} exists and was not installed by this package. Use --force to replace it.`);
  }
  if (options.dryRun) {
    for (const item of plan) console.log(`would install ${item.agent}: ${item.target}`);
    console.log(`would place helpers at ${path.join(helperRoot, 'scripts')}`);
    return conflicts.length ? 1 : 0;
  }
  if (conflicts.length) return 1;

  ensureScripts(helperRoot);
  let written = 0;
  for (const item of plan) {
    const { skill, target } = item;
    fs.mkdirSync(target, { recursive: true });
    fs.writeFileSync(path.join(target, 'SKILL.md'), renderSkill(skill, helperRoot), 'utf8');
    fs.writeFileSync(
      markerPath(target),
      JSON.stringify(
        {
          package: packageJson.name,
          version: packageJson.version,
          skill: skill.name,
          category: skill.category,
          scope: options.scope,
          supportRoot: helperRoot,
          installedAt: new Date().toISOString(),
        },
        null,
        2,
      ) + '\n',
      'utf8',
    );
    written += 1;
  }
  console.log(`Installed ${written} skill copy/copies for ${options.agents.join(', ')} (${options.scope}).`);
  for (const agent of options.agents) console.log(`  ${agent}: ${targetRoot(agent, options.scope)}`);
  console.log(`  helpers: ${path.join(helperRoot, 'scripts')}`);
  console.log('Restart or reload your agent, then use /skills (or $skill-name in Codex).');
  return 0;
}

function uninstall(options) {
  const roots = options.agents.map((agent) => ({ agent, root: targetRoot(agent, options.scope) }));
  let removed = 0;
  for (const { agent, root } of roots) {
    for (const installed of installedSkills(root)) {
      const category = installed.marker.category || 'general';
      const matches = selectSkills(
        [{ name: installed.name, category, description: '', text: '' }],
        options,
      ).length > 0;
      if (!matches) continue;
      if (options.dryRun) {
        console.log(`would remove ${agent}: ${installed.dir}`);
      } else {
        fs.rmSync(installed.dir, { recursive: true, force: true });
        console.log(`removed ${agent}: ${installed.dir}`);
      }
      removed += 1;
    }
  }
  if (removed === 0) console.log('No installed copies matched.');
  else if (options.dryRun) console.log(`Would remove ${removed} installed skill copy/copies.`);
  else console.log(`Removed ${removed} installed skill copy/copies. Helper files were left in place.`);
  return 0;
}

function listSkills(options) {
  const skills = selectSkills(loadSkills(), options);
  console.log(`${skills.length} skill(s):`);
  for (const skill of skills) console.log(`  [${skill.category}] ${skill.name}`);
  return skills.length ? 0 : 1;
}

function main(argv) {
  let options;
  try {
    options = parseArgs(argv);
  } catch (error) {
    if (!(error instanceof UsageError)) throw error;
    console.error(`infrastructure_skills_n_scripts: ${error.message}`);
    console.error('Run with --help for usage.');
    return 2;
  }
  if (options.help) {
    process.stdout.write(HELP);
    return 0;
  }
  if (options.version) {
    console.log(packageJson.version);
    return 0;
  }
  if (options.list) return listSkills(options);
  if (options.uninstall) return uninstall(options);
  return install(options);
}

try {
  process.exitCode = main(process.argv.slice(2));
} catch (error) {
  console.error(`infrastructure_skills_n_scripts: ${error.message}`);
  process.exitCode = 1;
}
