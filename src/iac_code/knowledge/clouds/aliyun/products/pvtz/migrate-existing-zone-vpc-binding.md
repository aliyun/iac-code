# 接管既有 Zone 的 VPC 绑定（ALIYUN::PVTZ::ZoneVpcBinder）

返回[云解析 PrivateZone 入口](knowledge://clouds/aliyun/products/pvtz/pvtz.md)。

## 何时采用

现网内网权威 Zone 已经绑定生产 VPC，要把这批绑定关系迁入资源栈并由 `ALIYUN::PVTZ::ZoneVpcBinder` 统一维护目标状态时读本页（[ZoneVpcBinder 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-pvtz-zonevpcbinder)）。只是新建绑定、增删 VPC、按条件切换或故障排查，先读[绑定与按条件切换 Zone 的 VPC 集合](knowledge://clouds/aliyun/products/pvtz/bind-zone-vpcs.md)与[排查 Zone 的 VPC 绑定失效](knowledge://clouds/aliyun/products/pvtz/troubleshoot-zone-vpc-binding.md)；本页只处理既有关联的接管与保护，不重复字段约束。

`Vpcs` 是该 Zone 的完整目标状态，不是增量补丁：官方属性摘要写明留空会解绑该 Zone 已绑定的全部 VPC（[属性摘要](https://help.aliyun.com/zh/ros/developer-reference/aliyun-pvtz-zonevpcbinder#concept-jld-wdy-dhb)）；只写新增 VPC 时，未写入的存量生产 VPC 也按目标状态被解绑。首次接管就要把仍须生效的存量 VPC 与新增 VPC 写入同一完整列表，后续条件切换沿用绑定专题的完整列表规则。

## 接管前四项证据

缺一项不执行栈更新：

1. **现网绑定清单**：记录目标 `ZoneId` 与每条既有 VPC 关联的 `VpcId`、`RegionId`，逐项核对 `RegionId` 与 VPC 实际地域，并标注取证来源。曾由栈管理时可读栈事件、栈输出与绑定资源返回的 `Vpcs`；从未纳管或栈内证据不足时用控制台绑定关系佐证。输出 `Vpcs` 的子字段结构未在已核实来源给出，逐项比对时查官方 schema 或 `GetResourceType`。同时记录绑定是否已由其他栈或栈外工具维护；不要用 `ALIYUN::PVTZ::Rule` 或 `DATASOURCE::PVTZ::Rule` 的 `Vpcs` 输出代替权威 Zone 绑定清单，那是转发规则自身的关联 VPC。
2. **导入支持结论**：Zone 本体与绑定资源分别判定。`ALIYUN::PVTZ::Zone` 与 `ALIYUN::PVTZ::ZoneVpcBinder` 是两类资源；[官方导入支持列表](https://help.aliyun.com/zh/ros/user-guide/resource-types-that-support-drift-detection-and-resource-import)的 PrivateZone 节列有 `ALIYUN::PVTZ::Zone`、未列 `ALIYUN::PVTZ::ZoneVpcBinder`（2026-12 核对，写导入模板前复查）。未列为可导入类型时，不为绑定资源写资源导入更改集；若官方列表后续列入，标识符属性仍按[官方方法](https://help.aliyun.com/zh/ros/user-guide/obtain-a-resource-identifier-property-for-resource-import)经 `GetResourceTypeTemplate` 与 `GetTemplateSummary` 获取，不凭字段名猜。
3. **更改集动作与保留对象**：按本次目标参数创建[更改集](https://help.aliyun.com/zh/ros/user-guide/create-a-change-set)，记录动作是创建、列表级修改、替换还是移出栈、受影响 VPC 清单，以及 `DeletionPolicy`/`ReplacementOption` 实际配置。目标列表必须包含仍须生效的既有 VPC 与新增 VPC。`DeletionPolicy: Retain` 保护的是资源对象被移出栈或删栈时的删除动作（[Resources 语法](https://help.aliyun.com/zh/ros/user-guide/resources)），不是保护 `Vpcs` 中的某个列表项；把 VPC 从列表移除仍按目标状态解绑，不能靠 `Retain` 阻止。替换控制见[创建解析转发规则](knowledge://clouds/aliyun/products/pvtz/create-forward-rule.md)“替换更新的风险与控制”，`UpdateStack` 默认不允许替换，确需替换先预览删除范围。
4. **切换后复核项**：预先写明要复核的 `VpcId`、`RegionId`、目标 VPC 内解析行为与栈事件。执行后核对绑定资源返回的 `Vpcs` 覆盖接管前清单中仍须生效的 VPC，再从这些 VPC 实测解析命中该 Zone；返回值证明绑定关系，不证明记录存在或解析命中。

## 导入或迁移路径

- **绑定资源确认可导入**：对目标栈（可为空栈）创建并执行“资源导入”更改集，模板属性与实际绑定一致、必须含 `DeletionPolicy`，执行前确认只纳管目标绑定，导入后做偏差检测（流程见[创建解析转发规则](knowledge://clouds/aliyun/products/pvtz/create-forward-rule.md)“迁移与既有资源保护”）。导入后回读栈内资源清单与现网绑定清单，不能凭 Zone 导入成功推断绑定也被导入。
- **绑定资源未列入导入支持或不用导入**：走迁移路径。目标栈声明 `ALIYUN::PVTZ::ZoneVpcBinder`，`ZoneId` 指向既有 Zone，`Vpcs` 写“仍须生效的存量绑定 + 新增绑定”的完整并集；生产解析显式 `DeletionPolicy: Retain`。过渡态与最终态都核对不超过 10 个 VPC，逐项写 `VpcId`/`RegionId`；字段上限与更新路径见[绑定专题](knowledge://clouds/aliyun/products/pvtz/bind-zone-vpcs.md)。
- **从旧栈迁到新栈**：先确定唯一所有者，规划旧资源移出、保留或迁移。旧栈绑定资源移出前显式 `DeletionPolicy: Retain`；移出或删除对现网关联的实际影响未在已核实来源给出专门判定，先经更改集与栈事件确认，再在新栈写全目标列表后执行，避免两处声明交错覆盖。同一 Zone 并存两份绑定声明时的云端合并/覆盖行为未核实，以更改集、栈事件和控制台关系为准。

## 执行与失败处理

1. **先对齐再变更**：把接管前清单与目标清单逐项比对，确认仍须生效的存量 VPC 没有被漏写或错写地域；再按目标参数创建更改集，确认动作和影响范围与预期一致。
2. **执行后复核**：栈事件确认实际动作与更改集一致 → 返回 `Vpcs` 覆盖仍须生效的 VPC 且 `RegionId` 正确 → 从目标 VPC 实测解析命中该 Zone → 记录差异并进入修复。模板校验、栈更新成功与 `Retain` 都不证明现网关联符合业务目标。
3. **接管稳定后再增删**：后续新增、删除或条件切换按绑定专题“更新路径判定”分类；既有项子字段改写或换 `ZoneId` 触及不可更新字段，先核实替换或更新失败路径，每次更新都提交完整目标列表并预览更改集。
4. **失败后先取证**：停止重复执行同一更新；回读云端当前绑定清单与栈事件，区分参数或引用错误、目标列表漏项、所有权冲突、替换或删除动作。修正模板或目标值后重新创建更改集，确认动作和影响范围再执行；不要用空列表、切换条件或删建绑定来“刷新”结果。

## 易错边界

- 目标列表只写新增 VPC，会把存量生产关联挤出目标状态；空列表是解绑全部，不是接管占位。
- Zone 可导入不等于绑定已纳管；导入支持按资源类型分别判定，也不套用 `ALIYUN::PVTZ::Rule` 的结论。
- `Retain` 不能防止列表级解绑，也不能替代更改集对删除/替换范围的确认；替换时旧物理绑定是否保留未在已核实来源说明，不依赖该推断。
- 既有绑定归属不明时先盘点所有权，不重复声明新建；发现另一份绑定声明时以更改集、栈事件和控制台关系确认实际效果。
- 接管后只看栈状态不核对返回 `Vpcs` 与 VPC 内实测，会漏掉“目标列表写错但更新成功”的静默解绑。
