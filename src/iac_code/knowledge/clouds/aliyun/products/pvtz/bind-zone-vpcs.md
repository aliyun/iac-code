# 绑定与按条件切换 Zone 的 VPC 集合（ALIYUN::PVTZ::ZoneVpcBinder）

返回[云解析 PrivateZone 入口](knowledge://clouds/aliyun/products/pvtz/pvtz.md)。

## 何时采用

`ALIYUN::PVTZ::ZoneVpcBinder` 用于绑定或解绑 Zone 与专有网络列表：内网权威 Zone 关联 VPC 后才在对应 VPC 内生效，只建 Zone 不绑定不生效。要增删某个 Zone 的 VPC 关联，或同一模板按环境开关、地域参数在两套绑定集合（如测试 VPC 与生产 VPC）之间切换时，用本资源把绑定集合声明为随栈管理的目标状态，并先做下文“更新路径判定”（[ZoneVpcBinder 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-pvtz-zonevpcbinder)）。

本资源绑定的是权威 Zone 的生效范围，不是转发规则的生效范围。Zone 本体的取值、纳管与同栈创建顺序见[管理内网权威域名与 VPC 关联](knowledge://clouds/aliyun/products/pvtz/manage-private-zone.md)，转发场景见[创建解析转发规则](knowledge://clouds/aliyun/products/pvtz/create-forward-rule.md)。

## 依赖与输入约束

目标 Zone 须已存在或由同栈资源提供。以下属性名（含列表项子字段名）、必填性、“允许更新”列与输出以[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-pvtz-zonevpcbinder)为准；完整约束查 `GetResourceType`：

- `ZoneId`（String）必填、**不允许更新**：目标 PrivateZone 的 Zone ID，用 `ZoneId` 而非 `ZoneName`。同栈创建时用 `Ref` 引用 Zone 取 `ZoneId`（官方示例即此写法），由 ROS 推导创建顺序。
- `Vpcs`（List）必填、**允许更新**：该 Zone 的目标绑定集合，最多支持 10 个 VPC（schema `Length` 为 `Min 0 / Max 10`）。
- 列表项 `VpcId`、`RegionId`（String）均必填、**均不允许更新**：`RegionId` 填该 VPC 实际所在地域，跨地域绑定逐项写对。经 Json 参数传入时保持 `[{"VpcId": "...", "RegionId": "..."}]` 的对象列表结构，勿压成字符串。
- 列表留空不是“保持不变”：官方属性摘要写明留空会解绑该 Zone 已绑定的全部 VPC（[ZoneVpcBinder 属性摘要](https://help.aliyun.com/zh/ros/developer-reference/aliyun-pvtz-zonevpcbinder#concept-jld-wdy-dhb)）。空列表仅用于明确解绑全部，属破坏性目标状态；条件分支每支都要给出完整目标列表，勿作“保持不变”或占位。
- 勿与转发规则混用：`Vpcs` 在本资源是绑定输入，在 `ALIYUN::PVTZ::Rule` 与 `DATASOURCE::PVTZ::Rule` 只是输出，写进规则的 `Properties` 不会补绑定；两者都不绑定 VPC，只读数据源也不满足“由栈新建或配置绑定”，各自必填输入与输出见[创建解析转发规则](knowledge://clouds/aliyun/products/pvtz/create-forward-rule.md)与[查询与复用既有转发规则](knowledge://clouds/aliyun/products/pvtz/query-forward-rule.md)。

关键：`Vpcs` 可更新不等于可原地改写既有项；增删整项与改写既有项走不同更新路径，判定与核实见下文“更新路径判定”。

## 参数化输入与复核

外部输入逐项参数化时按本资源核对，必填性与输出引用的通则和官方出处见[入口](knowledge://clouds/aliyun/products/pvtz/pvtz.md)“输入与输出约定”：

- 本资源只有 `ZoneId`、`Vpcs` 两个必填输入：`ZoneId` 映射 String 参数，`Vpcs` 映射 Json 参数并承载对象列表。`RegionId` 是列表项内字段，不是资源级属性，不要为它单设资源级输入，也不要用它替代 `VpcId`。
- 逐个 `Ref` 核对指向本资源所需输入，勿把 `ALIYUN::PVTZ::Rule` 的 `EndpointId`/`ForwardIp` 等误作本资源输入；`NoEcho`、`Required` 等附加字段仅在调用方明确点名时写入，不臆加；“必填参数”指省略 `Default`，非写 `Required`（见入口“输入与输出约定”）。
- 回读参数对象与下游引用：资源属性只绑定本资源必填输入，输出写法与禁用替代见下文“返回值与引用”。

## 返回值与引用

`Fn::GetAtt` 仅两项：`ZoneId`（Zone 的 ID）、`Vpcs`（绑定的 VPC，即该 Zone 当前的生效范围）。输出要读 Zone ID 时写（`ZoneBinder` 仅为示例逻辑 ID）：

```json
{"Fn::GetAtt": ["ZoneBinder", "ZoneId"]}
```

不得对未列出的属性写 `Fn::GetAtt`，也不能用资源自身 `Ref` 或输入参数代替返回属性。`Ref` 返回值与输出 `Vpcs` 的子字段结构未在已核实来源给出，需要时查官方 schema 或 `GetResourceType`，不凭字段名推断。规则类资源的八项输出与此不同，见[创建解析转发规则](knowledge://clouds/aliyun/products/pvtz/create-forward-rule.md)“返回值与引用”。

## 更新路径判定：增删整项还是改写既有项

官方“允许更新”列分层：列表可更新，项内 `VpcId`/`RegionId` 与 `ZoneId` 不可更新（见上文）。判定顺序：先看 `ZoneId` 是否变化（变化走第 5 步核实）→ 对齐切换前后两份列表、分类差异 → 只有增删走列表级更新，存在既有项字段改写走核实路径。

第 3、4 步的更改集须按**切换后的参数取值**创建：条件由参数决定，控制台在“配置参数”页填目标环境的取值，CLI 用 `CreateChangeSet` 提交模板与参数；沿用旧取值预览看不到本次差异（[创建更改集](https://help.aliyun.com/zh/ros/user-guide/create-a-change-set)）。逐条执行：

1. **写全目标列表**：写出切换前后两份完整列表；条件模板逐分支各写一份，每支独立核对不超过 10 个 VPC、每项 `VpcId`/`RegionId` 必填。
2. **分类差异**：按业务上的既有绑定项对齐新旧列表，区分新增整项、删除整项与既有项字段改写（同一既有绑定的 `VpcId` 或 `RegionId` 变化，含保留列表位置只换项内容）。模板侧旧 (`VpcId`, `RegionId`) 组合消失、新组合出现，不能单独证明 ROS 按整项增删处理；同一既有项任一子字段变化时，先按第 4 步核实。ROS 按位置还是按内容匹配列表项未在已核实来源给出，以更改集与栈事件为准。`VpcId` 不变而 `RegionId` 变化属于改写既有项，不是增删。
3. **只有增删、既有项原样保留**：落在 `Vpcs` 的允许更新范围内，10 个上限内按列表级更新对待，保留原逻辑 ID 原地更新 `Vpcs`；执行前用[更改集](https://help.aliyun.com/zh/ros/user-guide/create-a-change-set)预览，确认实际动作是修改而非替换。
4. **存在既有项字段改写**：触及不可更新子字段，不能因列表可更新就假定可原地改写，也不要未核实就断言必然替换。先经更改集/栈事件并对照官方定义，核实 ROS 判定为替换还是更新失败，再选迁移路径：
   - 判定为替换：[UpdateStack](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-updatestack) 的 `ReplacementOption` 默认 `Disabled`，确需替换先预览删除范围再放开（更改集配置中也要选择是否启用替换更新）；替换先删后建，期间该 Zone 的 VPC 绑定可能中断，安排在变更窗口执行。替换控制与 `DeletionPolicy` 保留保护见[创建解析转发规则](knowledge://clouds/aliyun/products/pvtz/create-forward-rule.md)“替换更新的风险与控制”“迁移与既有资源保护”，同一套 ROS 流程适用于本资源。
   - 判定为更新失败或不可原地改写：修正模板，或把改动重述为两次列表级更新——先新增新项（过渡态并集仍 ≤10）、验证后再移除旧项，避免先解绑造成的解析空窗；每步先用更改集确认变更类型与预判一致，不反复原地重试。
   - 设计允许时优先把“换 VPC/换地域”表达为整项的新增与移除（均属列表级增删），从源头避开不可更新子字段。
5. **换 Zone（`ZoneId` 变化）**：触及不可更新字段，按替换路径规划，实际动作以更改集确认；一个绑定资源的两套绑定集合必须同 Zone。按环境换 Zone 是另一对 Zone 与绑定资源各自带条件，不是一个绑定资源换 `ZoneId`；迁移时先就绪新 Zone 的绑定与记录再切换。
6. **执行后验证**：从目标 VPC 验证解析命中该 Zone，核对栈事件确认变更范围与预期一致，不臆断云端结果。

## 条件作用于绑定列表的判定与写法

推荐单一绑定资源常驻、条件只作用于 `Vpcs` 取值，绑定集合的所有权始终在一个资源上。条件与函数语法见 [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)“条件部署”“常用函数”，官方出处见 [Conditions](https://help.aliyun.com/zh/ros/user-guide/conditions)与 [Fn::If](https://help.aliyun.com/zh/ros/user-guide/function-if)。局部片段（`UseProdVpcs` 为条件名，`ProdVpcs`/`TestVpcs` 为承载两份完整列表的示例参数，命名按具体模板约定）：

```json
"Vpcs": {"Fn::If": ["UseProdVpcs", {"Ref": "ProdVpcs"}, {"Ref": "TestVpcs"}]}
```

逐条自查，差异分类与核实走上文“更新路径判定”：

1. 开关参数 `AllowedValues` 收敛全部环境取值，条件在 `Conditions` 用 `Fn::Equals` 等定义；每个允许值（含 `Default`）恰好落入一份列表，两分支互斥且覆盖无遗漏，多值用 `Fn::Or`/`Fn::Not` 归组（判定同[查询与复用既有转发规则](knowledge://clouds/aliyun/products/pvtz/query-forward-rule.md)“选型与条件分支判定”）。
2. 两份列表可分别由无默认值的 Json 参数传入，各自按“更新路径判定”第 1 步写全并核对上限与逐项子字段；空列表不作“保持不变”占位。
3. 切换差异按“更新路径判定”第 2 步分类：没有共同项只说明模板侧整组移除/新增，仍须更改集确认；既有项子字段被改写时走第 4 步核实。
4. `ZoneId` 两分支同值；条件只作用于 `Vpcs` 属性值时，资源在两支下都创建，不需要给资源绑 `Condition`。下游引用 Zone ID 或绑定列表时用同一绑定资源的输出。
5. 改为“按条件启用/停用整个绑定”时，绑定资源与引用其结果的输出绑同一 `Condition`；只条件化输出不能阻止资源创建，也不能裸引用未命中分支的资源。条件由真变假时该资源移出栈、绑定不再由栈维护，按删除风险对待：实际动作先经更改集确认，承载生产解析时显式 `DeletionPolicy: Retain` 并预览删除范围（`Delete`/`Retain` 机制见“更新路径判定”第 4 步所引专题）。
6. 改用两个条件互斥的绑定资源各声明一套列表时：条件必须互斥且覆盖全部允许取值；每份 `Vpcs` 都是完整集合（置空即全部解绑）。同一 Zone 并存两份声明时的云端合并/覆盖行为未在已核实来源给出，先经更改集/栈事件确认；切换意味着旧分支资源移出栈、新分支资源新建，期间绑定连续性未核实，下游用 `Fn::If` 在两资源同名输出间取值。优先单资源加 `Fn::If`。
7. 执行前按切换后的参数取值预览更改集，执行后验证解析与栈事件（第 3、6 步）。

## 易错边界

- 空列表是解绑全部 VPC 的破坏性操作，不是无操作；从列表移除的 VPC 即被解绑，该 Zone 不再在其内应答，生产环境安排变更窗口。“内网域名突然不生效”先核对绑定列表是否被切成空集或错误集合、`RegionId` 是否与 VPC 实际地域一致，症状分流见[排查 Zone 的 VPC 绑定失效](knowledge://clouds/aliyun/products/pvtz/troubleshoot-zone-vpc-binding.md)，记录与递归代理见[管理内网权威域名与 VPC 关联](knowledge://clouds/aliyun/products/pvtz/manage-private-zone.md)。
- 上限按切换后的目标列表整体计，先增后删的过渡态并集超过 10 个 VPC 会触上限，两步都要核对；绑定超过 10 个 VPC 不过校验。
- 条件漏值或重叠、裸引用未命中分支，会表现为绑定缺失或重复声明。
- 改写既有项或换 Zone 先看更改集判定，不盲目原地重试，也不未预览就放开替换。
