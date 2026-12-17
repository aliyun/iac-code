# 实例创建失败的条件分诊与处置边界（ALIYUN::SearchEngine::Instance）

返回[产品入口](knowledge://clouds/aliyun/products/searchengine/searchengine.md)。本页只在栈新建实例的创建请求已发出并返回失败（含提交即被取值校验拒绝、创建失败后回滚）、需要决定修正什么与是否重试时读。创建尚未发出（缺值校验、参数未供值）不属本页，按入口「参数绑定与条件化」补齐输入；创建前的网络/账号/计费准备见[新建实例](knowledge://clouds/aliyun/products/searchengine/create-instance.md)，容量取值定稿见[创建前容量配置归位与定稿](knowledge://clouds/aliyun/products/searchengine/create-capacity-finalization.md)。数据源查询报错走[查询模板报错排查](knowledge://clouds/aliyun/products/searchengine/query-instances.md)；已建成实例要调整配置走[配置迁移与既有实例保护](knowledge://clouds/aliyun/products/searchengine/migrate-instance-config.md)，两者不适用本页分诊。

## 何时采用与处置边界

- 先分流「新建 vs 更新既有资源」：以栈事件/资源状态与产品侧核实是否已有可服务实例。创建失败不是既有实例变配信号；未确认建成前，不启用替换更新或迁移。
- 十项创建属性官方均标「必须：是、允许更新：否」（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-searchengine-instance#concept-af82769)）；该标记约束的是已建成实例的更新语义，取值须在创建期一次定稿，不存在「先建成再原地改」的补救，也不构成创建失败的修复路径。
- **不适用既有实例迁移与替换更新**：替换更新是资源栈更新的一种形式，作用于已创建资源（[替换更新资源](https://help.aliyun.com/zh/ros/user-guide/perform-a-replacement-update-for-a-stack-resource)）；启用替换更新（`ReplacementOption: Enabled`）、更改集、`PreviewStack`、新建实例迁移数据并切换 `Endpoint`/`InstanceId` 引用等[配置迁移](knowledge://clouds/aliyun/products/searchengine/migrate-instance-config.md)路径只适用于已建成实例。收到「启用替换更新修复创建失败」的提议应判定不适用，回到下文创建期条件核对。
- 正确路径：定位违例 → 修正创建期属性取值或前置依赖 → 重试创建（仍走新建路径）。输入未修正就重复提交不产生新证据；容量与规格须在创建期定稿（[创建前容量配置归位与定稿](knowledge://clouds/aliyun/products/searchengine/create-capacity-finalization.md)）。
- 数据源只读，`RefreshOptions` 刷新不能修复创建失败；也不要用反复重建/重试掩盖未核实的取值。
- 官方资源文档未给出创建失败的错误码枚举与云侧配额限制：按实际错误信息归类，不臆造错误码，也不把未知错误当成字段约束。

## 第一步：回读绑定、条件与类型（先于改取值）

先读栈事件/资源状态中的失败描述，定位到具体属性或依赖，再逐个资源核对（逐项回读细则见[查询模板报错排查](knowledge://clouds/aliyun/products/searchengine/query-instances.md)）：

- 资源类型是 `ALIYUN::SearchEngine::Instance`（新建），不是 `DATASOURCE::SearchEngine::Instances`（只读查询不能创建）。
- 调用方明确给出的绑定照用；其余参数按模板既有命名约定回读参数条目名、属性键、`Ref` 目标与下游引用，不把资源类型名当资源声明键。
- 检查是否误用另一资源的输入：业务属性（如 `ChargeType`）不得 `Ref` 交付开关、其他资源输入/输出或类型名；数据源的 `InstanceId`/`ResourceGroupId`/`RefreshOptions` 是查询输入，不能绑到创建属性。`Qrs*` 与 `Searcher*` 同形字段不按出现顺序信任绑定，回读要点见[新建实例](knowledge://clouds/aliyun/products/searchengine/create-instance.md)。
- 参数类型按资源定义映射：`QrsNum`/`SearcherNum`/`SearcherDocSize` 整数用 `Type: Number` 并传入整数，其余 String；小数属类型违例，不是容量不足。
- 资源与引用其输出的输出项挂同一 `Condition` 且当前成立；条件未启用时资源不创建，那不是创建失败。`Fn::GetAtt` 只取本资源支持的 `InstanceId`/`Endpoint`，不用 `Ref` 自身；创建与只读返回属性不可互换（数据源只有 `InstanceIds`/`Instances`，`InstanceId` 是其输入不是输出）。
- 口令经 `NoEcho: true` 参数传入，`NoEcho` 只影响回显、不放宽取值校验。缺值校验由「未传参且无 `Default`」触发、`Required` 只是展示元数据，属创建前校验，见[新建实例](knowledge://clouds/aliyun/products/searchengine/create-instance.md)「外部输入与参数元数据」，不要与创建失败混淆。
- 绑定与条件无误仍失败，再按报错指向的字段进入第二至四步；不要跳过回读直接改取值。

## 第二步：已核实取值违例，修正参数值后重试创建

以下约束均已核实（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-searchengine-instance#concept-af82769)与 ROS `GetResourceType` schema）。修正的是参数传入值或绑定，不是属性名、类型名或校验规则；修正后重新创建即可，不需要迁移或替换更新。完整账号/口令规则见[新建实例](knowledge://clouds/aliyun/products/searchengine/create-instance.md)「实例账号与口令」。

- **口令格式被拒**：`Password` 仅小写字母和数字、长度 6–8 位。含大写字母、特殊字符或长度越界即取值违例：把经 `NoEcho` 参数传入的口令值修正为仅小写字母加数字、6–8 位后重试创建；不放宽规则、不套用其他产品的密码复杂度，也不把明文写进模板或输出。
- **用户名格式被拒**：`UserName` 字母开头，可含大小写字母、数字、下划线，长度 1–30。数字/下划线开头、含其他字符或超过 30 位才违例，修正参数值后重试；用户名允许大写而口令不允许，两者规则不可互套。
- **节点数被拒**：`QrsNum`/`SearcherNum` 为整数，schema 最小值 1。0、负数或非整数写法违例，按业务负载改到不小于 1 的整数后重试；查询侧与数据侧字段不互换，归位见[创建前容量配置归位与定稿](knowledge://clouds/aliyun/products/searchengine/create-capacity-finalization.md)。
- **计费取值被拒**：`ChargeType` 仅后付费，属性表列 `Postpay`；schema 给出的后付费写法见[新建实例](knowledge://clouds/aliyun/products/searchengine/create-instance.md)「计费方式」。先核对当前资源类型允许的写法，不臆造预付费取值，改为已核实的后付费取值后重试，不逐值试错。调用方坚持非按量付费则是计费前提未满足、不是可修正的取值违例：按[非按量付费新建闸门](knowledge://clouds/aliyun/products/searchengine/new-instance-billing-gate.md)暂停新建并核实，不适用「改后付费重试」。

## 第三步：网络归属

- `VSwitchId` 的交换机必须属于 `VpcId` 指定的 VPC，不匹配会导致部署失败；本资源不创建网络。
- 复用已有网络：经控制台或产品 API 核实交换机实际所属 VPC 与两个传入 ID 一致后再重试，不要只改其中一个 ID 凑匹配，也不要把网络归属不匹配当成规格或容量问题。
- 同栈新建网络：`Ref` 指向 `ALIYUN::ECS::VPC`、`ALIYUN::ECS::VSwitch` 的逻辑 ID，实例按依赖顺序在网络之后创建；两种方式的选择见[新建实例](knowledge://clouds/aliyun/products/searchengine/create-instance.md)「网络依赖」。
- 两属性均必填，不能为绕开报错删除。官方对 `VpcId`/`VSwitchId` 只标「约束：无」，未说明可用区、网段余量等前提；需要时按下一步查证，不在正文推断。

## 第四步：未核实项先查证，仍未核实即暂停

- 归入未核实项：`QrsSpec`/`SearcherSpec` 的规格枚举、`SearcherDocSize` 的单位/取值范围/最小值，以及属性表写「约束：无」而 schema 未给约束的字段——「约束：无」不等于无约束。
- 查证链：先按字段名查[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-searchengine-instance#concept-af82769)，再用 ROS `GetResourceType` 精确指定 `ALIYUN::SearchEngine::Instance` 复核，仍不完整再查 [OpenSearch 产品文档](https://help.aliyun.com/zh/open-search/)；顺序与停止边界见[资源资料核对与未核实项处理](knowledge://clouds/aliyun/products/searchengine/verify-resource-evidence.md)。
- 规格或存储取值被拒时先查证枚举与单位再改值，不靠反复提交探测合法值；查证得到可信取值后修正参数再重试创建。
- 官方页面不可达、域名解析失败、「API 元数据暂时不可用」属查证通道故障，不据此断言字段无约束或不受支持；按[资源资料核对与未核实项处理](knowledge://clouds/aliyun/products/searchengine/verify-resource-evidence.md)「通道故障分流」一次定性：域名解析失败即本次离线，不再发起联网调用，也不换入口/工具遍历；已核实项照用、未核实项按下条暂停。
- 仍无法核实即标记「未核实」并**暂停重试与提交**，把报错与已核对证据交回调用方或产品侧确认；不编造规格名、单位换算或推荐容量，不循环试错。

## 修正后重试与云侧原因

- 只有定位并修正了失败条件（绑定、取值或网络归属）后才重试创建；重试仍走新建路径（修正模板后重新创建），不是对既有实例启用替换更新或迁移。输入未修正时重复重试不产生新证据；未核实项未查清前暂停。
- 修正后重试仍失败时回到第一步重新回读，仍定位不到则暂停并交回证据，不无限循环重试。
- 错误指向账号限制、权限不足或服务侧状态时，官方资源文档未给出这些约束，按实际错误证据在产品侧核实；预览与更改集也不检查执行期失败（[什么是更改集](https://help.aliyun.com/zh/ros/user-guide/change-set-management/)），不要改字段取值试错。
- 重试创建成功后，容量与规格视为创建期定稿；后续变更才进入[配置迁移与既有实例保护](knowledge://clouds/aliyun/products/searchengine/migrate-instance-config.md)。

## 易错边界

- 把创建期取值问题当既有实例变配，去启用替换更新、`ReplacementOption: Enabled`、换逻辑 ID 重建或走数据迁移——不适用，回到创建期条件核对。
- 只回读绑定不核对取值，或只改取值不复查绑定。
- 规格取值被拒后连续换值试错，或把「约束：无」读成「无约束」；试错不能代替查证。
- 口令含大写字母被拒后放宽规则或套用其他产品复杂度：按仅小写字母加数字、6–8 位修正参数值后重试创建；也不要去掉 `NoEcho`、把明文口令写进模板或输出。
- 把口令规则套到用户名（或反之），把查询节点数复制成数据节点数，把类型违例当容量不足。
- 用数据源刷新或只读查询「修复」创建失败：`DATASOURCE::SearchEngine::Instances` 不创建、不变配，也不能把查询结果当作实例已创建；是否已建成以栈事件与产品侧核实为准。
- 用一次创建成功代替字段核实，或用一次查证通道故障断言字段不受支持。
