# 切换转发规则的管理模式

返回[云解析 PrivateZone 入口](knowledge://clouds/aliyun/products/pvtz/pvtz.md)。

## 何时采用

把随栈创建的 `ALIYUN::PVTZ::Rule` 改为只读复用（`DATASOURCE::PVTZ::Rule`），或把规则移出资源栈管理但保留现网转发时，用本页。这是[条件化选型专题](knowledge://clouds/aliyun/products/pvtz/conditional-rule-selection.md)“由复用切新建”的反向操作：不另建规则，让同一条仍在承载内网 DNS 转发的规则脱离本栈创建资源的生命周期。始终新建见[创建专题](knowledge://clouds/aliyun/products/pvtz/create-forward-rule.md)；只读查询与刷新见[查询专题](knowledge://clouds/aliyun/products/pvtz/query-forward-rule.md)。

## 切换前：删除影响与保留策略

- **先分清栈内有无创建资源**：只有 `DATASOURCE::PVTZ::Rule` 时，翻转/改挂条件或移除数据源只影响本栈是否查询，不删除现网规则，无需设 `Retain` 或走下列保留流程，数据源的 `Remove` 也不是规则被删除的证据（[数据源资源](https://help.aliyun.com/zh/ros/user-guide/data-source-resources)）。下列流程针对栈内的 `ALIYUN::PVTZ::Rule` 创建资源。
- **移除创建资源可能删除现网规则**：[官方移除资源说明](https://help.aliyun.com/zh/ros/user-guide/remove-a-resource-from-a-stack)与 [Resources](https://help.aliyun.com/zh/ros/user-guide/resources) 明确，`DeletionPolicy` 为 `Delete` 时，从栈移除资源的同时删除资源本身；为 `Retain` 时仅移出栈、保留资源。待移除资源未设置 `DeletionPolicy` 或为 `Delete` 时，先更新为 `Retain`，不要直接移除。
- **改逻辑 ID 或加 `Count` 不是无害重命名**：[Resources](https://help.aliyun.com/zh/ros/user-guide/resources) 说明资源名在模板中唯一，向已有资源加 `Count` 会改变资源名并引发删除。换逻辑 ID（含改名成数据源逻辑 ID）或加 `Count`，旧资源名对应的现网规则按上述移除语义处理；确需改名时按“移除旧资源”走同样的 `Retain` 与更改集确认。
- **条件翻转为假不要默认安全**：官方只说明 `Condition` 为真才创建，未给出更新期条件由真变假的删除结论。条件翻转为假、删除资源声明或切到数据源分支，都按可能移除创建资源处理，用更改集核实动作。
- **保留策略作用对象**：`Retain` 设在创建资源 `ALIYUN::PVTZ::Rule` 上，保护的是云资源规则；数据源不承载规则生命周期，移除数据源或改绑 `RuleId` 不删除规则。整栈删除时 `Retain` 始终保留，`Delete` 是否保留由 `DeleteStack.RetainResources` 决定（[Resources](https://help.aliyun.com/zh/ros/user-guide/resources)）。保留式迁出不先解绑 VPC；解绑会中断该 VPC 内转发，只属于实际删除流程。

## 切换步骤与更改集确认（先保留、后移除）

1. 创建资源仍在模板中，单独更新其 `DeletionPolicy: Retain` 并执行；`DeletionPolicy` 与 `Type`、`Properties` 同级，不写进 `Properties`（[Resources](https://help.aliyun.com/zh/ros/user-guide/resources) 示例）。更改集中应为该资源 `Action: Modify`、`Scope` 含 `DeletionPolicy`（[数据结构](https://help.aliyun.com/zh/ros/user-guide/data-structures)）。已是 `Retain` 时可直接进入下一步，但仍须更改集确认。
2. 再在后续更新中移除创建资源、翻转条件或切到数据源分支。每步用[更改集](https://help.aliyun.com/zh/ros/user-guide/change-set-management/)（[创建与执行](https://help.aliyun.com/zh/ros/user-guide/create-a-change-set)）预览资源集合变化，结合保留策略确认现网规则不被删除后再执行。核对 `ResourceChange`（[数据结构](https://help.aliyun.com/zh/ros/user-guide/data-structures)）：`Action` 取 `Add`/`Modify`/`Remove`，`Remove` 官方释义为“释放资源”，表示该资源将从栈中移除/释放，不能仅凭它断定现网规则被删除或被保留，须结合 `DeletionPolicy` 判断；被移除的创建资源必须已带 `DeletionPolicy: Retain`，并用 `PhysicalResourceId`（`Action` 为 `Modify`/`Remove` 时有效，ROS 类型资源栈即资源 ID）核对被移除或修改的就是那条现网规则，再按官方保留语义确认保留。`Action: Modify` 时看 `Replacement`：`True` 会替换，`Conditional` 可能替换（仅 ROS 类型资源栈出现），`False` 才不替换；策略未设置/为 `Delete`、无法排除替换/重建或无法确认保留时停止。切到只读复用时数据源应为 `Add` 或 `Modify`，只写 `RuleId` 与可选 `RefreshOptions`，不搬入创建资源的五个必填属性（见[查询专题](knowledge://clouds/aliyun/products/pvtz/query-forward-rule.md)“依赖与输入”）；下游引用改指保留规则对应的数据源逻辑 ID，属性名不变。
3. 更改集不检查不支持更新属性、配额或权限（[CreateChangeSet](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-createchangeset)）。切换那次更新不要同时改 `ZoneName`、`Type`、`EndpointId`；启用 `ReplacementOption` 时，不可更新属性变更会删除重建并改变物理 ID，数据源改绑与新旧规则域名冲突见[创建专题](knowledge://clouds/aliyun/products/pvtz/create-forward-rule.md)“变更与删除”。更改集只预览资源动作，不证明数据源输出值或重查行为。
4. 执行后复核：按上文刷新判定确认本次是否重查；重查后读到目标规则属性才说明规则仍在；必要时按查询专题“栈外核对现网规则”用只读 API 确认规则与原 VPC 关联仍在。读不到先核对 `RuleId` 与规则是否被删除，不要靠新建规则“恢复”——新建是新规则、新 ID（见[创建专题](knowledge://clouds/aliyun/products/pvtz/create-forward-rule.md)）。

## 保留后归属与导入核实

- 保留式移除完成后，规则仍在云上，但不再由本栈创建资源维护；后续配置、解绑与删除由栈外流程或原维护方负责。本栈可用数据源按 `RuleId` 读取属性，不接管生命周期。
- **迁出到另一栈管理**：[官方移动资源说明](https://help.aliyun.com/zh/ros/user-guide/move-a-resource-between-stacks)明确一个资源只能存在于一个资源栈，路径是先以 `Retain` 从本栈移除并保留规则、再导入目标栈；导入前提是该类型在支持清单内，Rule 当前未列入（见下条），此路径现阶段不可用。
- **导入支持已核实：当前清单未列 Rule**：[官方支持清单](https://help.aliyun.com/zh/ros/user-guide/resource-types-that-support-drift-detection-and-resource-import)的“私有DNS服务PrivateZone”分节当前仅列 `ALIYUN::PVTZ::Zone`，未列 `ALIYUN::PVTZ::Rule`。因此现阶段不要按“Rule 可导入”规划迁出，按“`Retain` 保留 + 数据源复用”或交由栈外流程维护；也不要把 `Zone` 或其他 PVTZ 类型的支持外推到 Rule。清单随发布更新，执行前仍以现网清单逐条复核；若未来列入 Rule，再按下条导入前提核实。
- **若清单列入后的导入前提**：[官方导入流程](https://help.aliyun.com/zh/ros/user-guide/import-an-existing-resource-to-a-stack)要求模板含 `DeletionPolicy`（建议 `Retain`，官方提示“为防止资源被误删除，请务必设置该项”）、提供资源标识符并经更改集执行；导入到已有资源栈用 `ChangeSetType: IMPORT`，按 `ResourcesToImport` 给出 `LogicalResourceId`、`ResourceType` 与 `ResourceIdentifier`（[CreateChangeSet](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-createchangeset)）。标识符属性可按[官方方法](https://help.aliyun.com/zh/ros/user-guide/obtain-a-resource-identifier-property-for-resource-import)用 `GetResourceTypeTemplate` 的 `TemplateBody` 与 `GetTemplateSummary` 的 `ResourceIdentifierSummaries.ResourceIdentifiers` 核实。清单未列入或查不到标识符属性时，一律按“`Retain` 保留 + 数据源复用”处理，不尝试导入。
- **规则 ID 先取得再移除**：数据源 `RuleId` 必须指向保留下来的规则。官方资源页“返回值”只列 `Fn::GetAtt`，未列创建资源的 `Ref`；用 `DescribeResolverRules` 取 `Rules[].Id`（见[查询专题](knowledge://clouds/aliyun/products/pvtz/query-forward-rule.md)“栈外核对现网规则”）或经 `GetResourceType`/控制台确认，再用更改集 `PhysicalResourceId` 核对是同一条规则，移除前把 ID 落到参数等外部输入。移除后模板里不能再 `Ref`/`Fn::GetAtt` 该创建资源逻辑 ID，也不能用它喂数据源 `RuleId`。

## 改绑 RuleId 与输出重查

- [官方数据源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-pvtz-rule)中 `RuleId` 必填且允许更新。[官方数据源资源说明](https://help.aliyun.com/zh/ros/user-guide/data-source-resources)说明数据源与普通资源除作用不同外，引用、依赖、更新等功能完全相同，可被其他资源与 `Outputs` 引用：改绑 `RuleId` 是数据源这一栈资源的输入更新，只改变查询对象，下游照常 `Fn::GetAtt` 引用数据源，不迁移或删除规则本身。`RefreshOptions`（可选、允许更新）控制栈更新时是否重查，默认 `Never`；官方把作用范围限定在“资源栈更新时”，`Never` 不等于新增数据源不查询（见[查询专题](knowledge://clouds/aliyun/products/pvtz/query-forward-rule.md)“刷新语义”）。
- 按“`RuleId` 是否改绑 × `RefreshOptions`”判定输出是否重查：
  - 不改绑 + `Never`/省略：栈更新不重查同一查询对象，栈外变化不会进入输出。
  - 不改绑 + `Always`：栈更新时重查同一规则。
  - 改绑 + `Always`：输入更新被允许，栈更新时重查；执行后先核对 `ZoneName`、`RuleName`、`EndpointId` 等输出属于新 `RuleId` 对应规则，再让下游引用。
  - 改绑 + `Never`/省略：官方未明确该组合是否触发重查。不要假设输出必保留旧值，也不要假设必自动指向新规则；以下游实际读到的属性为准。需要确保读取新规则现状时，才用 `RefreshOptions: Always` 的栈更新再核对输出；迁移与改绑不要求新增该属性，也不要给数据源写 `DeletionPolicy`，调用方未要求时保持模板原有字段。仍不符时查绑定与数据源更新，不改规则配置。刷新只重读，不修复未生效规则。
- 下游 `Fn::GetAtt` 指向数据源逻辑 ID 与官方返回属性；两类资源均无 `RuleId` 输出。仅改数据源 `RuleId` 不会改写仍指向旧创建资源或旧数据源逻辑 ID 的引用，切换时须逐处核对引用目标。双分支互斥与同名输出合并见[条件化选型专题](knowledge://clouds/aliyun/products/pvtz/conditional-rule-selection.md)。

## 易错边界

- 未设 `Retain` 或未看更改集就移除/翻转创建资源，可能误删仍在转发的规则。
- 把改创建资源的逻辑 ID 或给它加 `Count` 当作无害重命名，忽略旧资源被移除带来的删除。
- 对只有数据源的栈套用创建资源的保留流程，或把“移除数据源不删规则”外推到创建资源的条件翻转；把保留寄托在数据源上同样不保护创建资源对应的云规则。
- 把条件为假当作更新期安全跳过，或把更改集预览当作已执行，都会漏掉删除风险。
- 看到 `Remove` 就一律执行或一律停止，而不核对 `Retain`、物理 ID 与替换风险。
- 移除前没先取得规则 ID，或移除后仍用旧创建资源的 `Ref`/`Fn::GetAtt` 喂数据源 `RuleId` 与下游。
- 把 `RuleId` 改绑当作规则迁移，或把 `RefreshOptions` 当作修复转发故障的手段、当作迁移必选动作顺手写入。
- 改绑后下游仍引用旧创建资源或旧数据源输出，继续读到旧规则属性。
- 把 `ALIYUN::PVTZ::Zone` 在导入清单内当作 Rule 也可导入，或未复核现网清单就尝试导入 `ALIYUN::PVTZ::Rule`。
