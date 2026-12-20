# SAE 保密字典（Secret）常见故障与配置排查

本专题属于 [SAE 产品入口](knowledge://clouds/aliyun/products/sae/sae.md)。单 Secret 任务读本页＋[镜像鉴权材料形态选型](knowledge://clouds/aliyun/products/sae/sae-secret-image-auth-material-selection.md)即可完成选型与接线；其余链接条件触发，不预读：配置项专题只在承载普通键值配置时读，[命名空间参数绑定与输出核对](knowledge://clouds/aliyun/products/sae/sae-namespace-binding-and-outputs.md)只在同栈接线命名空间或引用报错时读，[字段核对入口](knowledge://clouds/aliyun/products/sae/schema-lookup.md)只在字段未覆盖、摘录截断或出处冲突时读。本页四项必填、`SecretType` 取值、`Data` 包裹、默认命名空间写法与 `SecretId`／`NamespaceId` 输出已对照[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-sae-secret)核实，据此接线并回读，官方链接只作出处，「再确认一遍」「顺手核对」不构成抓取或检索理由；抓取失败只说明本次未取到证据，不重试同一查询，也不据此改判字段或支持范围。

## 何时选用与双匹配停止点

`ALIYUN::SAE::Secret` 是创建型资源，由栈在 SAE 命名空间内新建与配置保密字典，不能用只读数据源代替，也不替代命名空间资源或应用部署。属性、约束与返回值以页首官方资源定义为准。

- **先过选型门再接线**：用途为部署拉取镜像鉴权、材料确为镜像仓库用户名和密码，双匹配才继续创建；用途不符（数据库口令等非镜像凭据）或材料非用户名/密码（即使同属镜像鉴权）都停止套用并核实支持范围，不硬填类型、不生成模板、不宣称可部署。判定表、材料形态识别、取值范围差异、核实路径与逐项结论写法以[镜像鉴权材料形态选型](knowledge://clouds/aliyun/products/sae/sae-secret-image-auth-material-selection.md)为准，本页不重复。
- **凭据载体不等于已生效**：创建成功不代表应用已用上该凭据。应用侧引用方式不在资源定义内，按 [SAE 官方文档](https://help.aliyun.com/zh/sae/)的镜像部署说明核实，不在模板里臆造应用侧属性。账号密码由调用方通过参数传入（可用 `NoEcho` 遮蔽回显），模板、示例与输出不写真实凭据。
- **只读查询另查**：本知识库未覆盖 Secret 的只读数据源类型；查询已有 Secret 按[字段核对入口](knowledge://clouds/aliyun/products/sae/schema-lookup.md)查 ROS 资源目录与 `GetResourceType`，输出与引用边界见下文。

## 命名空间依赖与标识

- `NamespaceId` 必填，目标命名空间必须先存在。同栈新建时用 `ALIYUN::SAE::Namespace` 的 `NamespaceId` 输出传入，既给标识也建立先创建后使用的依赖；复用已有命名空间时由参数或 `DATASOURCE::SAE::Namespace` 提供标识。最短局部片段：

```json
"NamespaceId": {"Fn::GetAtt": ["<命名空间资源逻辑ID>", "NamespaceId"]}
```

- **默认命名空间只填地域 ID**：官方明确所在命名空间为默认命名空间时只需填写 RegionId：直接写地域字符串（如 `"NamespaceId": "cn-beijing"`），不拼 `ALIYUN::SAE::Namespace` 所用的 `RegionId:LogicalId` 复合标识，也不必先创建命名空间资源；自定义命名空间填其自身 ID，且地域与资源栈一致。命名空间不存在或地域不匹配时先按入口命名空间专题核对标识（数据源输出 `BelongRegion` 可核对地域归属）。不要把命名空间短版 ID 的字符/长度约束套到 Secret 的 `NamespaceId`。

## 创建约束与参数接线

依据官方资源页的「必须／允许更新／约束」列：`NamespaceId`、`SecretName`、`SecretType`、`SecretData` 四项均必填，缺任一项即不满足定义；不要因为数据源查询属性可选而放松创建输入。给定改动的属性名直接按下文「变更与更新后排查」判定能否原地更新。

- **模板顶层格式**：ROS JSON 模板顶层版本字段写 `"ROSTemplateFormatVersion": "2015-09-01"`，与 `Parameters`、`Resources`、`Outputs` 同级；`FormatVersion: "1.0"` 之类不是 ROS 模板头，必填属性齐全也会在模板格式校验处被拒。未覆盖的模板机制再查[官方 ROS 文档](https://help.aliyun.com/zh/ros/)。
- **类型**：`SecretType` 必填，双匹配成立后属性值为 `kubernetes.io/dockerconfigjson`，逐字一致（含 `kubernetes.io/` 前缀）；该固定值不是参数取值限制，不据此派生 `AllowedValues`；其他取值或材料形态按[镜像鉴权材料形态选型](knowledge://clouds/aliyun/products/sae/sae-secret-image-auth-material-selection.md)判断。
- **名称**：`SecretName` 必填，必须以字母开头，数字或下划线开头一定不满足。资源页允许字母、数字、下划线（`_`）组合；`GetResourceType` 摘要的 `AllowedPattern` 为 `^[a-zA-Z][a-zA-Z0-9_-]*$`（另含连字符 `-`）。两处不一致取更严格交集（字母开头＋字母数字下划线）；连字符可能过 schema 校验但资源页未列，确需先查官方定义。长度上限摘录未给出，需要时查 schema。该约束只属于 `SecretName`，不要加到 `NamespaceId`，也不要把短版 ID 的 20 字符、仅小写字母数字约束套过来。
- **数据格式**：`SecretData` 必填、类型为 Map、允许更新。官方格式是外层 Map 用 `Data` 键包裹键值对字符串（k 为键、v 为值，均按字符串填写），即序列化后的 JSON 对象字符串，不是嵌套对象。常见错误：键值对直接平铺在 `SecretData` 下、缺少 `Data` 外层、把 `Data` 写成对象、或把整段塞进 `String` 参数。写进 JSON 模板时内层引号按 JSON 规则转义（资源页示例排版未转义）。最短局部片段（属性节选，非完整模板、非凭据）：

```json
"SecretData": {"Data": "{\"k1\":\"v1\", \"k2\":\"v2\"}"}
```

  配置项 `Data` 直接写键值对象，Secret 须多一层 `Data` 包裹字符串，不可互换（[配置项专题](knowledge://clouds/aliyun/products/sae/sae-configmap-selection-and-change.md)）。
- **参数类型与绑定**：`SecretData` 是 Map（对象），承载参数用 `Json`，不能用 `String`；`NamespaceId`、`SecretName`、`SecretType` 为 String，整数用 `Number`、列表用 `Json`（可用类型见 [Parameters](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。调用方参数名只是取值标签，按绑定属性确定类型并接线，属性名按官方拼写固定。调用方已显式给出参数名或引用表达式的输入原样接线，其余输入才按调用方默认命名补齐；同一输入只对应一个来源，不重复建参数。重点检查业务属性没有误绑到控制开关／条件参数或另一个资源的输入，下游引用指向本资源输出。
- **必填与校验分属两层**：参数必填由不设置 `Default` 表达，勿写 `Required: true`（仅前端展示、不参与校验，见 [Parameters](https://help.aliyun.com/zh/ros/user-guide/overview-10)）；`NoEcho` 只遮蔽回显，不是类型、名称或格式校验，也不扩大资源当前支持用途。
- **声明字段按调用方逐项点名的清单写**：只被点名 `NoEcho` 的参数就只加 `NoEcho`。`AllowedValues`、`AllowedPattern`、`MaxLength` 只在调用方对该参数逐项给出取值／模式／长度限制时才写，给出时原样照抄完整列表，不裁剪不扩充。以下三类都不是取值限制，据此补写会加一道调用方没要求、还挡住 schema 允许取值的校验：①条件式通用写法约定（如「有取值限制时用 `AllowedValues` 表达」）未逐项列出取值——约定本身不是限制，不要替调用方补写；②资源页「当前支持」只列 `kubernetes.io/dockerconfigjson`——那是用途支持范围，属性取值逐字写它即可，不是参数单值白名单；③`GetResourceType` 摘要的宽枚举（另含 `Opaque`、`kubernetes.io/tls`）——那是属性语法边界，不是调用方限制。调用方点名要限制某参数却未列举取值时，查该属性当前 schema 的完整 `AllowedValues` 原样照抄（[字段核对入口](knowledge://clouds/aliyun/products/sae/schema-lookup.md)），取不到标未确认，不自造单值白名单；指定值超出资源页已列范围先按选型专题判定。
- **条件与依赖**：资源与其输出受同一条件控制，已有同语义条件优先复用、不新建重复条件；条件关闭时输出不得引用未创建的资源。同栈先建命名空间再建 Secret，引用链完整；无直接引用时按需 `DependsOn`（[资源（Resources）](https://help.aliyun.com/zh/ros/user-guide/resources)、[条件（Conditions）](https://help.aliyun.com/zh/ros/user-guide/conditions)）。

## 输出引用

`Fn::GetAtt` 可用输出仅 `SecretId`（Secret 实例 ID）与 `NamespaceId`（所在命名空间 ID），逻辑 ID 必须指向 Secret 资源本身；要实例 ID 取 `SecretId`，不用 `Ref` 或输入参数代替。不要对 Secret 引用 `SecretName`、`SecretData`、`SecretType` 等输入属性或命名空间数据源的详情字段；`Ref` 返回值现有摘录未覆盖，使用前查官方定义。

## 变更与更新后排查

轮换、改名、改类型或迁移命名空间按下表分流；仅 `SecretData` 允许更新。

| 属性 | 允许更新 | 操作决策 |
|---|---|---|
| `SecretData` | 是 | 可原地轮换；保持名称、类型、命名空间原值，核对 `Data` 包裹格式与取值确实变化，再核对下游引用。 |
| `SecretName` | 否 | 改名按新建或替换规划。 |
| `SecretType` | 否 | 改类型先按选型专题做用途与材料形态双匹配，再按新建或替换规划。 |
| `NamespaceId` | 否 | 迁移命名空间先核对目标命名空间与应用影响，再按新建或替换规划；目标写法随默认／自定义命名空间切换，不沿用旧值。 |

含任一不可更新属性的整次更新落入替换预案，不与单纯轮换混同。先确认 ROS 更新行为与影响（`SecretId` 是否变化、旧实例删除、下游引用与应用拉取凭据）：可接受替换时直接改属性；不能接受中断时在栈内新增 Secret 承载新名称／类型／命名空间，先切换下游引用并确认应用侧改用新凭据，再移除旧资源。两条路径都先用更改集预览（[CreateChangeSet](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-createchangeset)、[资源（Resources）](https://help.aliyun.com/zh/ros/user-guide/resources)）；需保留旧实例时按[迁入与保护](knowledge://clouds/aliyun/products/sae/sae-namespace-import-and-protection.md)的资源级 `DeletionPolicy: Retain`（不写入 `Properties`）与栈级保护机制处理。替换致 `SecretId` 变化时重新核对引用旧 ID 的输出与下游资源，`NamespaceId` 输出用于确认归属。

**更新后没生效**按顺序确认：改的是否确为 `SecretData`（改名、类型或换命名空间不属于原地更新）→ 更改集是否已执行、栈事件是否成功 → 应用侧是否重新部署／拉取镜像。Secret 更新与应用重新拉取镜像／部署的联动官方摘录未覆盖，不要假设栈更新成功即应用侧凭据生效，先查 [SAE 产品文档](https://help.aliyun.com/zh/sae/)的部署与镜像文档。

## 未覆盖字段

`dockerconfigjson` 内层键名、非用户名/密码的镜像鉴权材料是否支持、应用侧引用与凭据生效联动、名称长度上限、`Ref` 返回值、输出 `NamespaceId` 是否带地域前缀均不在资源页摘录内，按[字段核对入口](knowledge://clouds/aliyun/products/sae/schema-lookup.md)查官方定义或 `GetResourceType`，或按 [SAE 官方文档](https://help.aliyun.com/zh/sae/) 的镜像部署说明核实，未确认前不臆造键名、应用属性或「更新即生效」结论。其他产品的凭据资源（如 KMS Secret）不是本类型的定义依据。
