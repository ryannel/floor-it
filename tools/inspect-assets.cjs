// Validate every glTF actually shipped with the game. Install gltf-validator
// into a scratch directory and add its node_modules to NODE_PATH.
const fs = require('node:fs')
const { validateBytes } = require('gltf-validator')
async function inspect() {
    const folder=process.argv[2]||"assets"
    const models = fs.readdirSync(folder, {recursive: true}).filter(s=>s.endsWith(".glb")).sort()
    if (!models.length) throw Error("No GLB assets")
    let errors=0, warnings=0
    const issues = new Map()
    for (const path of models) {
        const {issues: result, info} = await validateBytes(fs.readFileSync(folder + "/" + path), {uri:path,maxIssues:0})
        errors+=result.numErrors
        warnings+=result.numWarnings
        console.log(path, info.totalTriangleCount, 'triangles,', result.numErrors,'errors,',result.numWarnings,'warnings')
        for (const m of result.messages) {
            if (!issues.has(m.code)) issues.set(m.code, [0,path,m.pointer,m.message])
            issues.get(m.code)[0]++
        }
    }
    for (const [k,v] of issues) console.log(k,...v)
    console.log(models.length,'models,',errors,'errors,',warnings,'warnings')
    if (errors || warnings) process.exitCode = 1
}
inspect().catch(e=>{ console.error(e); process.exitCode=1 })
