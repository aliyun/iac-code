# 在 ROS 栈中创建 OOS 运维模板

返回[OOS 产品入口](knowledge://clouds/aliyun/products/oos/oos.md)。本专题对应 `ALIYUN::OOS::Template`；只读复用已有模板见[查询并复用已有 OOS 模板](knowledge://clouds/aliyun/products/oos/query-template.md)。

## 何时采用

- 需要把运维模板作为栈的一部分交付，随栈统一创建、更新、删除，并通过返回值把模板 ID 交给其他资源或栈输出。
- 模板已在云端存在、由其他方式维护、本栈只需读取时，改用数据源查询，避免同名冲突与重复管理。

## 依赖与输入

调用方提供模板名称与符合 OOS 语法的正文（String 参数或字面量），正文语法见 [OOS 产品文档](https://help.aliyun.com/zh/oos/)。以下属性均位于 `Properties` 下，约束依据[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-oos-template)：

- `Content`（string，必填，允许更新）：OOS 模板正文，必须是 JSON 或 YAML 格式文本，最大 64 KB（schema 长度上限 65536）。在 ROS JSON 模板中作为字符串提供，可 `Ref` 引用 String 参数，注意字符串转义。
- `TemplateName`（string，必填，不允许更新）：最多 200 字符，仅限字母、数字、短横线（-）、下划线（_），不能以 `ALIYUN`、`ACS`、`ALIBABA`、`ALICLOUD` 开头。名称同时是数据源的查询键，命名要在创建前定好。
- `ResourceGroupId`（string，可选，允许更新）：资源组 ID。
- `Tags`（map，可选，允许更新）：标签键值映射，最多 20 个键值对，是 map 而非键值对象列表。分组与标签仅在有明确分组、计费或检索需求时写入。

逐个创建资源按调用方的明确绑定核对输入：`TemplateName` 与 `Content` 必须分别接入该资源的名称和正文，不能仅凭参数名相似推断用途。`Content` 经 `Ref` 传参时应引用正文 String 参数，不能误接业务开关、模板名称或其他资源的输入；同时检查各属性中的 `Ref` 及下游 `Fn::GetAtt`、`Outputs` 引用，排除跨资源串接。需要输出本次创建资源的模板 ID 时，`Fn::GetAtt` 应指向同一创建资源的 `TemplateId`，不能用 `Ref` 替代资源返回值。

参数定义也受调用方的字段范围约束：要求仅使用指定字段或不另加元数据时，只保留明确要求的参数字段，例如名称与正文 String 输入不得自行附加 `Description`。字段在 [ROS Parameters 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)中合法，不等于符合本次交付范围。

最短局部片段（仅示意 `Properties`）：

```json
"Properties": {
  "Content": {"Ref": "TemplateContent"},
  "TemplateName": {"Ref": "TemplateName"}
}
```

## 操作决策

- **同名模板冲突（`IgnoreExisting`，可选布尔，不允许更新）**：`False` 时 ROS 执行唯一性检查，存在同名模板则创建报错；`True` 时不检查唯一性，存在同名模板则跳过创建，且非 ROS 创建的模板在栈更新或删除阶段也会被忽略。只有明确接受同名时跳过、且不要求本栈创建或接管已有模板时才考虑 `True`；要求同名冲突显式报错时用 `False`。官方定义未给出默认值，需要确定默认行为时查 `GetResourceType`。若目的只是复用已有模板，优先用数据源，而不是靠 `IgnoreExisting` 跳过创建。
- **更新与改名**：对已经创建成功的栈内资源，`Content`、`Tags`、`ResourceGroupId` 允许原地更新；`TemplateName`、`IgnoreExisting` 不允许更新，改名或切换同名策略需替换资源，不能靠在栈更新中直接修改这两个属性来原地修复。
- **返回值**（`Fn::GetAtt` 合法属性）：`TemplateId`（模板 ID，常用于栈输出及与数据源查询结果核对）、`TemplateName`（供同栈数据源引用，同时形成创建先后依赖）、`ExecutionPolicy`（执行策略）。返回值的具体类型与嵌套结构以官方 schema 为准。

## 创建失败排查与修复

本节只处理 `ALIYUN::OOS::Template`。先根据实际栈事件区分首次创建失败、已纳管资源更新失败与 ROS 引用配置错误，并核对云端是否已有同名对象。[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-oos-template)给出了输入约束，但未列出完整错误码或报错文案；以下按错误来源定位，不依赖未经核实的文案匹配，具体事件、回滚结果与云端状态以实际环境为准。

### 1. 按名称、正文与引用定位

1. **名称唯一性**：在 OOS 云端核对是否已有同名模板及其归属。`IgnoreExisting=False` 时，同名已存在会导致创建报错；`True` 时同名会跳过创建，不能把无冲突报错当成新建成功。`DATASOURCE::OOS::Template` 要求查询目标已经存在，查询失败还可能受权限等因素影响，不能仅凭一次查询失败认定名称未占用。
2. **名称合法性**：即使不存在同名，也依次核对字符集、保留前缀与 200 字符上限。名称只允许字母、数字、短横线和下划线，不得以 `ALIYUN`、`ACS`、`ALIBABA`、`ALICLOUD` 开头。`IgnoreExisting` 只改变同名检查，不能绕过这些限制。
3. **正文及输入绑定**：按上述绑定关系与参数字段范围，逐资源检查实际 `Ref`、参数定义与下游引用，再对解析后的 `Content` 正文字符串独立检查 JSON/YAML 格式与 64 KB 上限。外层 ROS JSON 能解析，不代表内层 OOS 正文有效；语法有效也不等于 OOS 内部语义、权限或云端创建已验证。需要调用方显式提供外部输入时，不设置 `Default` 即可；不要仅为表达“必填”额外添加 `Required: true`。[ROS Parameters 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)说明 `Required` 仅影响前端是否显示必填，不参与参数验证，也不能替代实际传值。
4. **资源类型与输出引用**：若错误指向 `Ref`、`Fn::GetAtt` 或返回属性，而非云端创建，按创建资源与数据源各自支持的返回值核对，不跨资源借用属性，也不由返回值反推输入属性。创建资源支持 `TemplateId`、`TemplateName`、`ExecutionPolicy`；数据源的返回清单见[查询专题](knowledge://clouds/aliyun/products/oos/query-template.md)。

### 2. 按当前状态与修复目标选择路径

首次创建尚未成功时，修正输入后按实际栈状态重新执行创建，并以云端结果确认；不能把离线校验通过当作创建成功。只有模板已由本栈创建并进入更新阶段，才能把修改 `Content`、`Tags` 或 `ResourceGroupId` 作为原地更新。云端已有对象或创建状态不明时，先确认其归属与栈状态，不要直接用 `IgnoreExisting=True` 掩盖冲突。

- **正文不合法或超限**：修正 `Content`。已纳管资源可原地更新；首次创建失败则修正输入后重新创建。无需为正文问题改名或切换 `IgnoreExisting`。
- **名称不合法**：修正名称并走替换资源路径。新名称通过字符集、保留前缀和长度检查后，仍须重新检查唯一性，避免把格式错误修成同名冲突。
- **`False` 下同名冲突且本栈必须新建独立模板**：保持 `False`，改用经云端确认未占用的合规名称并走替换路径，让再次冲突显式失败；不能为绕过冲突改成 `True`。
- **只需读取或复用已有模板**：改用 `DATASOURCE::OOS::Template`，不要让创建资源以跳过创建冒充交付。
- **明确接受同名时跳过，且不要求本栈创建或接管已有模板**：才可考虑同名并使用 `IgnoreExisting=True` 的替换方案；这表示接受前述跳过及非 ROS 模板更新、删除忽略行为，完成后须按下文核验。`True` 不能修复名称或正文自身的合法性。
- **仅调整分组或标签**：`Tags`、`ResourceGroupId` 可原地更新，但不能修复名称或正文错误。

### 3. `IgnoreExisting=True` 时排除假成功

同名已存在时，`True` 会跳过创建，因此栈完成、资源返回非空或输出有值，都不能单独证明“本栈新建了模板”或“本次 `Content` 已交付”。

- **创建前消除歧义**：记录同名模板是否已存在。严格要求本栈新建时，使用创建前已确认未占用的名称并保持 `IgnoreExisting=False`；已有同名时的 `True` 部署不能作为新建成功证明。
- **创建后核对标识与正文**：读取创建资源的 `TemplateId`、`TemplateName`，与 OOS 云端实际对象的 ID 和名称对照。需要确认正文时，再通过只读数据源核对 `Content`，必要时用 `Hash` 辅助比对；数据源不能通过 `Fn::GetAtt` 返回 `TemplateName`。依赖、刷新和一致性检查见[查询专题](knowledge://clouds/aliyun/products/oos/query-template.md)。
- **结合实际创建证据判断归属**：对象存在、标识对应且正文一致，只能证明查询到预期对象或内容符合预期，不能单独证明由本栈创建。还应结合本次栈创建事件与云端创建记录或操作审计（以环境实际提供的信息为准）核对；官方返回值清单没有专门的“本栈创建”标记。

官方定义未说明跳过创建时的返回值、物理资源 ID 和事件细节，也未给出以 `CreatedBy` 判定栈归属的依据；这些行为需查官方资料或实测。其他 ROS 栈创建的同名对象在更新、删除阶段如何处理，官方定义同样未明确，不应类推非 ROS 模板的忽略规则。

## 易错边界

- `Content` 的 JSON/YAML 要求指 OOS 正文本身的格式，与外层 ROS 模板的格式是两回事；OOS 正文的内部结构属于 OOS 自身语法，不要展开为 ROS 属性层级。
- `ExecutionPolicy` 只出现在返回值列表，官方属性表没有同名输入属性；不得凭返回值反推 `Properties` 字段，需要时查 `GetResourceType`。
- 创建后供同栈数据源查询时，先创建后查询的依赖写法、条件一致与一致性核对，以及两类资源返回值集与 `Content`/`Tags` 输入输出方向的差异，见[查询专题](knowledge://clouds/aliyun/products/oos/query-template.md)。
