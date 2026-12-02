import * as THREE from 'three'

interface CompiledProgram {
  cacheKey: string
  usedTimes: number
}

interface MaterialRecord {
  programs?: Map<string, CompiledProgram>
}

interface MaterialRecords {
  get(material: THREE.Material): unknown
}

export class ProgramKeeper {
  readonly kept = new Map<string, CompiledProgram>()

  constructor(readonly records: MaterialRecords) {}

  hold(group: THREE.Object3D) {
    group.traverse((object) => {
      if (!(object instanceof THREE.Mesh)) return
      const materials: THREE.Material[] = Array.isArray(object.material)
        ? object.material
        : [object.material]
      for (const material of materials) {
        for (const program of (this.records.get(material) as MaterialRecord).programs?.values() ??
          []) {
          if (this.kept.has(program.cacheKey)) continue
          program.usedTimes++
          this.kept.set(program.cacheKey, program)
        }
      }
    })
  }
}
