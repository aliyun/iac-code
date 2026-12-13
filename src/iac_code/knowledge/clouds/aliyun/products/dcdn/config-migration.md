# 配置迁移与既有资源保护

产品入口见[全站加速 DCDN](knowledge://clouds/aliyun/products/dcdn/dcdn.md)。本页说明把控制台或旧资源栈管理的加速域名配置纳入 `ALIYUN::DCDN::Domain` 资源栈管理时的现状核对，以及入栈后修改配置的更新能力边界与保护做法。更新能力分类依据[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dcdn-domain)属性表逐项标注的“允许更新”；字段含义见[域名接入与回源配置](knowledge://clouds/aliyun/products/dcdn/domain-onboarding.md)与[加速区域与可选能力](knowledge://clouds/aliyun/products/dcdn/acceleration-scope.md)。

## 何时采用

- 迁移入栈：已在控制台或其他栈接入的加速域名，计划改由本栈模板管理其配置。
- 入栈后变更：想在模板中调整回源地址、加速区域、健康检测 URL、资源组或标签后执行栈更新。
- 只需引用已有域名的 CNAME、ARN 而不纳管时不必迁移，复用与条件创建的选择见[环境切换与输出引用](knowledge://clouds/aliyun/products/dcdn/conditional-deployment.md)，本页不重复其示例。

## 逐项更新能力

[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dcdn-domain)属性表按字段逐项标注“允许更新”，据此分两类：

- 允许栈内更新（标“是”）：`CheckUrl`（健康检测 URL）、`ResourceGroupId`（资源组 ID）、`Tags`（标签列表整体）、`TopLevelDomain`（顶级接入域，仅白名单用户可配置，适用条件见[加速区域与可选能力](knowledge://clouds/aliyun/products/dcdn/acceleration-scope.md)，普通账号不涉及）。
- 不允许更新（标“否”）：`DomainName`（加速域名）、`Sources`（回源地址列表，列表项 `Type`、`Content`、`Priority`、`Port`、`Weight` 也均标“否”）、`Scope`（加速区域），以及既有标签项的 `Key` 与 `Value`。
- 标签要区分层级：允许更新的是 `Tags` 列表整体，列表项 `Key`/`Value` 标“否”；不要据此推断可以直接改写既有标签的键或值，增删或改写标签前先核实具体栈更新行为，不要当作普通打标调整直接提交栈更新。
- 允许更新标记可能随资源版本变化，每次变更前以官方文档或 ROS `GetResourceType`（`ResourceType=ALIYUN::DCDN::Domain`）的当前结果复核。

## 入栈前的现状核对

把已有域名配置写入模板时，不可更新字段必须与线上现状一致，不要借入栈之机顺手“修正”配置：

1. 采集现状：从 DCDN 控制台域名配置页、官方查询接口或旧栈的模板与输出，记录当前 `DomainName`、`Sources` 全部列表项（含 `Type`、`Content`、`Priority`、`Port`、`Weight`）、`Scope`、既有 `Tags` 项的 `Key`/`Value`，以及 `CheckUrl`、`ResourceGroupId`。
2. 逐项比对：入栈模板中的 `DomainName`、`Sources`、`Scope` 与既有标签项键值必须与线上现状完全一致；发现差异先确认是线上现状如此还是模板写错，改模板对齐现状，不要把“想改成的目标值”直接写进入栈模板，否则首次栈更新就会引入非预期变更。
3. 纳管与改配置分离：`CheckUrl`、`ResourceGroupId`、`Tags` 等允许更新项首次入栈时也先对齐现状，入栈后再逐项栈更新；把“纳管”与“改配置”分成两次变更执行，缩小首次变更面并便于定位问题。
4. 核实纳管方式与前提：官方资源文档将本资源定义为“添加全站加速域名”，未说明对已存在域名的导入或接管行为，不要假定声明资源即可接管已有域名，也不要在新栈重复声明同一 `DomainName`（见[环境切换与输出引用](knowledge://clouds/aliyun/products/dcdn/conditional-deployment.md)）。确需迁移管理权时，先按官方文档核实重复添加与纳管行为，确认域名归属与接入前提已满足（见[域名接入与回源配置](knowledge://clouds/aliyun/products/dcdn/domain-onboarding.md)），避免与旧栈或控制台双重管理同一域名造成配置漂移。
5. 走 ROS 资源导入时按官方前提准备：[资源导入概述](https://help.aliyun.com/zh/ros/user-guide/overview-6)说明资源导入必须与更改集结合使用，模板要同时包含栈内原有资源与待导入资源，待导入资源必须设置 `DeletionPolicy`（官方建议设为 `Retain` 防止误删），并要求资源类型支持待导入资源的属性与取值、先取得资源标识符；导入完成后建议做偏差检测确认模板与实际配置一致。
6. 先确认本类型在支持清单内：[支持偏差检测和资源导入的资源类型](https://help.aliyun.com/zh/ros/user-guide/resource-types-that-support-drift-detection-and-resource-import)按云服务列出的清单中未出现 DCDN，因此不要假定 `ALIYUN::DCDN::Domain` 可以直接导入或可用偏差检测核对；规划纳管前对照该清单与 `GetResourceType`（`ResourceType=ALIYUN::DCDN::Domain`）复核。清单未列出不等于永久不支持，也不代表可以导入，按当前官方结果判断。

## 后续变更：先核实，再选择

- 只改允许更新项（`CheckUrl`、`ResourceGroupId`、`Tags` 列表）：修改模板后执行栈内更新。
- 要改 `Sources`、`Scope`、`DomainName` 或既有标签键值：这些字段官方标注不允许更新，直接在模板里修改并执行栈更新不等于原地生效，可能更新失败，也可能触发资源替换、影响在用加速域名。官方属性表只标“否”，未说明具体栈行为，不要把“否”当作“必定替换”或“必定失败”；具体是报错拒绝还是删除重建，以[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dcdn-domain)、[ROS 更新资源栈说明](https://help.aliyun.com/zh/ros/user-guide/update-a-stack)或 `GetResourceType`（`ResourceType=ALIYUN::DCDN::Domain`）核实为准，不据字段名推断；提交更新前先用更改集预览本次变更的影响，见下节。`GetResourceType` 临时不可用时的重试与回退见[配置核对与故障回退](knowledge://clouds/aliyun/products/dcdn/verification-and-fallback.md)。
- 核实后二选一：行为允许时走栈内更新；涉及替换风险时选择受控重建——先备份线上配置、新配置先行验证，评估对 CNAME、域名解析与业务流量切换的影响，安排低峰窗口并准备回退方案，确认无误后再处理旧资源；未核实前不要对承载业务的栈直接修改不可更新字段。
- 替换或删除可能波及在用域名时，先核实资源保留与删除保护做法（导入场景的 `DeletionPolicy` 要求见上节，更新过程的资源栈策略见下节），不要假定删栈或替换不影响线上域名。
- 漂移防护：绕过栈在控制台改动配置会使模板与线上漂移；下次栈更新前重新执行现状核对。

## 更新前预览与既有资源保护

- 更改集预览：官方说明更改集用于在更新生效前预览影响，例如本次更新是否会删除或替换关键资源，只有更改集执行成功后栈更新才真正生效，执行前还能检查与修改模板（[使用更改集更新资源栈](https://help.aliyun.com/zh/ros/user-guide/create-a-change-set)）。改动不可更新字段前先用更改集看清影响，不要直接提交栈更新。
- 替换更新开关：控制台更新资源栈时可配置“是否启用替换更新”，同时可配置资源栈策略、超时设置等选项（[如何更新资源栈](https://help.aliyun.com/zh/ros/user-guide/update-a-stack)）。涉及在用加速域名时，按业务影响决定是否允许替换，不要沿用默认设置一路确认。
- 资源栈策略：用于防止栈内资源在更新过程中被意外更新或删除；设置策略后默认拒绝未显式允许的更新，重叠语句中 `Deny` 覆盖 `Allow`，要保护某个资源就对其写 `Deny`。它只在资源栈更新过程中生效，不是 RAM 那样的访问控制；确需更新受保护资源时用临时覆盖策略，仅本次更新生效、不永久改变原策略（[如何使用资源栈策略](https://help.aliyun.com/zh/ros/user-guide/stack-policies)）。把承载业务的加速域名资源纳入保护，可降低误改回源地址或加速区域时被顺带更新的风险。
- 保护不等于免核实：策略与更改集只影响本次栈更新的处理方式，不改变属性表标注的更新能力，也不保证域名解析与业务流量不受影响；替换或重建仍需按上节评估 CNAME、解析与流量切换。

## 易错边界

- 把“模板里改了字段”当作“线上原地生效”，漏看属性表的“允许更新”标记。
- 入栈模板的不可更新字段与线上现状不一致，首次纳管即引入偏差，把迁移做成了隐式变更。
- 把 `Tags` 列表允许更新误读为可以任意改写既有标签项的 `Key`/`Value`。
- 只核对 `Sources` 的 `Content`，漏比 `Priority`、`Port`、`Weight` 等列表项字段。
- 把“允许更新：否”直接当作“必定替换”或“必定失败”，不做核实就断言后果。
- 未核实替换行为就改动在用域名的回源地址或加速区域并执行栈更新，忽视解析与服务连续性影响。
- 把资源导入当作所有资源类型通用能力，未对照官方支持清单就规划把已有 DCDN 域名导入资源栈。
- 跳过更改集预览直接提交更新，事后才发现关键资源被删除或替换。
- 把资源栈策略当成访问控制或永久禁改，或不知道可用临时覆盖策略放行本次更新。
