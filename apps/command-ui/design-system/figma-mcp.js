/**
 * Figma MCP (Model Context Protocol) Integration for SUPNUM AI COMMAND
 *
 * This module provides a bridge between the AI agents and Figma design files.
 * It allows agents to:
 * - Read design tokens, components, and frames from Figma
 * - Sync design tokens to the codebase
 * - Validate implementation against design specs
 * - Generate component code from Figma designs
 *
 * Usage:
 *   import { FigmaMCP } from './figma-mcp';
 *   const figma = new FigmaMCP({ token: process.env.FIGMA_TOKEN });
 *   const tokens = await figma.getDesignTokens('FILE_KEY');
 *   await figma.syncTokensToCodebase(tokens);
 */

import { readFileSync, writeFileSync, mkdirSync } from 'fs';
import { join, dirname } from 'path';
import { fileURLToPath } from 'url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = dirname(__filename);

interface FigmaConfig {
  token: string;
  fileKey: string;
  teamId?: string;
}

interface DesignToken {
  name: string;
  value: string;
  type: 'color' | 'spacing' | 'typography' | 'borderRadius' | 'shadow' | 'other';
  description?: string;
  figmaId?: string;
}

interface FigmaComponent {
  id: string;
  name: string;
  description?: string;
  variants?: FigmaComponent[];
  properties?: Record<string, any>;
}

interface FigmaFrame {
  id: string;
  name: string;
  children?: FigmaFrame[];
  components?: FigmaComponent[];
}

export class FigmaMCP {
  private config: FigmaConfig;
  private baseUrl = 'https://api.figma.com/v1';

  constructor(config: FigmaConfig) {
    this.config = config;
  }

  private async fetchFigma(endpoint: string): Promise<any> {
    const response = await fetch(`${this.baseUrl}${endpoint}`, {
      headers: {
        'X-Figma-Token': this.config.token,
      },
    });

    if (!response.ok) {
      throw new Error(`Figma API error: ${response.status} ${response.statusText}`);
    }

    return response.json();
  }

  /**
   * Get design tokens from a Figma file
   * Expects tokens to be stored as styles in the file
   */
  async getDesignTokens(): Promise<DesignToken[]> {
    const file = await this.fetchFigma(`/files/${this.config.fileKey}`);
    const tokens: DesignToken[] = [];

    // Extract color styles
    if (file.styles) {
      for (const [id, style] of Object.entries(file.styles)) {
        const s = style as any;
        if (s.style_type === 'FILL' && s.color) {
          tokens.push({
            name: s.name,
            value: this.rgbToHex(s.color),
            type: 'color',
            description: s.description,
            figmaId: id,
          });
        } else if (s.style_type === 'TEXT') {
          tokens.push({
            name: s.name,
            value: JSON.stringify({
              fontFamily: s.fontFamily,
              fontSize: s.fontSize,
              fontWeight: s.fontWeight,
              lineHeight: s.lineHeightPx,
              letterSpacing: s.letterSpacing,
            }),
            type: 'typography',
            description: s.description,
            figmaId: id,
          });
        } else if (s.style_type === 'EFFECT') {
          tokens.push({
            name: s.name,
            value: JSON.stringify(s.effects),
            type: 'shadow',
            description: s.description,
            figmaId: id,
          });
        }
      }
    }

    return tokens;
  }

  /**
   * Get all components from a Figma file
   */
  async getComponents(): Promise<FigmaComponent[]> {
    const file = await this.fetchFigma(`/files/${this.config.fileKey}`);
    const components: FigmaComponent[] = [];

    if (file.components) {
      for (const [id, component] of Object.entries(file.components)) {
        const c = component as any;
        components.push({
          id,
          name: c.name,
          description: c.description,
          properties: c.variantProperties,
        });
      }
    }

    return components;
  }

  /**
   * Get frames/pages from a Figma file
   */
  async getFrames(): Promise<FigmaFrame[]> {
    const file = await this.fetchFigma(`/files/${this.config.fileKey}`);
    const frames: FigmaFrame[] = [];

    const traverse = (node: any): FigmaFrame | null => {
      if (node.type === 'FRAME' || node.type === 'PAGE') {
        const frame: FigmaFrame = {
          id: node.id,
          name: node.name,
        };

        if (node.children) {
          frame.children = node.children.map(traverse).filter(Boolean);
        }

        return frame;
      }
      return null;
    };

    if (file.document) {
      const rootFrames = traverse(file.document);
      if (rootFrames) frames.push(rootFrames);
    }

    return frames;
  }

  /**
   * Sync design tokens to the codebase tokens.json
   */
  async syncTokensToCodebase(tokensPath: string = join(__dirname, 'tokens.json')): Promise<void> {
    const tokens = await this.getDesignTokens();
    const existing = JSON.parse(readFileSync(tokensPath, 'utf-8'));

    // Merge tokens into existing structure
    for (const token of tokens) {
      this.mergeToken(existing, token);
    }

    // Write back
    writeFileSync(tokensPath, JSON.stringify(existing, null, 2));
    console.log(`Synced ${tokens.length} design tokens to ${tokensPath}`);
  }

  private mergeToken(obj: any, token: DesignToken): void {
    const parts = token.name.split('/');
    let current = obj;

    for (let i = 0; i < parts.length - 1; i++) {
      const part = parts[i];
      if (!current[part]) current[part] = {};
      current = current[part];
    }

    const lastPart = parts[parts.length - 1];
    current[lastPart] = {
      value: token.value,
      type: token.type,
      ...(token.description && { description: token.description }),
      ...(token.figmaId && { figmaId: token.figmaId }),
    };
  }

  private rgbToHex(color: { r: number; g: number; b: number; a?: number }): string {
    const r = Math.round(color.r * 255);
    const g = Math.round(color.g * 255);
    const b = Math.round(color.b * 255);
    return `#${r.toString(16).padStart(2, '0')}${g.toString(16).padStart(2, '0')}${b.toString(16).padStart(2, '0')}`;
  }

  /**
   * Validate implementation against design specs
   * Compares CSS variables in the codebase with Figma tokens
   */
  async validateImplementation(cssVarsPath: string): Promise<{
    matched: number;
    missing: string[];
    mismatched: { token: string; figma: string; code: string }[];
  }> {
    const tokens = await this.getDesignTokens();
    const cssContent = readFileSync(cssVarsPath, 'utf-8');

    // Extract CSS custom properties
    const cssVars: Record<string, string> = {};
    const regex = /--([\w-]+):\s*([^;]+);/g;
    let match;
    while ((match = regex.exec(cssContent)) !== null) {
      cssVars[match[1]] = match[2].trim();
    }

    const matched: string[] = [];
    const missing: string[] = [];
    const mismatched: { token: string; figma: string; code: string }[] = [];

    for (const token of tokens) {
      const cssKey = token.name.toLowerCase().replace(/\//g, '-');
      const figmaValue = token.value;

      if (cssVars[cssKey]) {
        const codeValue = cssVars[cssKey];
        if (this.valuesMatch(figmaValue, codeValue)) {
          matched.push(token.name);
        } else {
          mismatched.push({ token: token.name, figma: figmaValue, code: codeValue });
        }
      } else {
        missing.push(token.name);
      }
    }

    return { matched: matched.length, missing, mismatched };
  }

  private valuesMatch(figma: string, code: string): boolean {
    // Normalize both values for comparison
    const normFigma = figma.replace(/\s+/g, '').toLowerCase();
    const normCode = code.replace(/\s+/g, '').toLowerCase();
    return normFigma === normCode;
  }
}

/**
 * Generate React component code from Figma component
 */
export async function generateComponentCode(
  figma: FigmaMCP,
  componentName: string,
  outputDir: string
): Promise<string> {
  const components = await figma.getComponents();
  const component = components.find(c => c.name === componentName);

  if (!component) {
    throw new Error(`Component "${componentName}" not found in Figma`);
  }

  // Generate TypeScript React component
  const code = `import React from 'react';
import styles from './${componentName}.module.css';

interface ${componentName}Props {
  className?: string;
  children?: React.ReactNode;
  // Add variant props based on Figma variants
${component.variants?.map(v => `  ${v.name}?: '${v.name}';`).join('\n') || '  // No variants defined'}
}

export const ${componentName}: React.FC<${componentName}Props> = ({
  className = '',
  children,
  ...props
}) => {
  const variantClasses = Object.entries(props)
    .filter(([key, value]) => value)
    .map(([key, value]) => styles[key + '-' + value])
    .join(' ');

  return (
    <div className={\`${styles.root} \${variantClasses} \${className}\`} {...props}>
      {children}
    </div>
  );
};

export default ${componentName};
`;

  const outputPath = join(outputDir, `${componentName}.tsx`);
  mkdirSync(outputDir, { recursive: true });
  writeFileSync(outputPath, code);

  return outputPath;
}

export default FigmaMCP;