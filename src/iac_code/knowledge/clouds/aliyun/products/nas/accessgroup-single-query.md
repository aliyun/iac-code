# 单个权限组的按名称查询核实

返回产品入口：[文件存储 NAS](knowledge://clouds/aliyun/products/nas/nas.md)。本页适用于 `DATASOURCE::NAS::AccessGroup` 的只读查询：已知权限组名称，在调整挂载绑定或授权变更前核实该组的类型、规则数与被挂载点引用数，并逐项核对参数绑定与输出引用。权限组创建约束见入口页；盘点多个权限组见[权限组列表查询接入与配置保留](knowledge://clouds/aliyun/products/nas/accessgroups-query-preservation.md)。

## 何时采用

- 已知单个既有权限组名称，需要读取这一个对象的当前事实：`AccessGroupType` 核对网络类型，`RuleCount` 核对授权规模，`MountTargetCount` 核实是否仍被挂载点引用，`Description` 辅助确认对象用途，再决定复用、调整授权还是迁移挂载点。
- 该类型是单对象查询：`AccessGroupName` 必填，查询目标就是这个名称对应的权限组。不知道完整名称、需要确认有哪些组或做名称级盘点时，改用 `DATASOURCE::NAS::AccessGroups`；列表查询返回名称列表与详情列表，不能替代本类型的单对象返回清单。
- 本查询只读，不创建、不修改、不接管权限组生命周期。不要用 `ALIYUN::NAS::AccessGroup` 创建资源来“核实”既有对象；那是创建动作，两者输入与返回属性也不相同。
- 只需把已知权限组名传给挂载点时，直接用无默认值参数以 `Ref` 绑定，不必声明查询；权限组在同一模板创建时，直接用 `Fn::GetAtt` 读取创建资源返回的 `AccessGroupName`。

## 输入条件与参数命名

- 本数据源仅接受两个输入：`AccessGroupName`（String，必填，允许更新）与 `RefreshOptions`（String，可选，允许更新，取 `Always` 或 `Never`，默认 `Never`）。不要把创建资源或挂载点的输入（如 `AccessGroupType`、`FileSystemType`、`NetworkType`、`Description`）当作查询条件；类型、规则数、挂载点引用数与描述是查询返回结果，不是过滤输入。
- 区分资源属性名与调用方参数名：`AccessGroupName` 是数据源属性名，模板 Parameters 里声明的是调用方参数逻辑 ID，两者不必同名。调用方显式指定参数名或绑定关系时，显式绑定优先——属性值用 `Ref` 指向该指定参数并逐字使用其名称；仅对其余未单独指定的输入，按调用方声明的命名约定派生参数名，常见约定是资源逻辑 ID 拼接属性原名。
- 查询资源逻辑 ID 取调用方给定的业务标识，不要用资源类型名或类型后缀替代；若调用方点名输出或既有资源，未被点名的逻辑 ID 一律保留。改动查询逻辑 ID 时，所有引用它的 `Fn::GetAtt` 第一项同步更新。
- 排除重复生成的默认参数：同一属性只保留一个绑定来源。显式参数存在时，不要再按命名约定生成同属性的另一个参数；属性被点名不等于必须另建一套默认参数，也不要把裸属性名直接当参数名。
- 必填 `AccessGroupName` 对应的外部输入参数保持最小声明：`Type: String` 且不设 `Default`，创建资源栈时未传入参数值且未定义默认值即报错。必填性由「不设 `Default`」表达；ROS Parameters 的 `Required` 键仅影响控制台前端显示，不参与参数验证，调用方要求「必填」或「无默认值的必填参数」时该声明即已满足，不要因「必填」字样再添加 `Required` 键。调用方限定仅使用指定字段、不另加元数据或策略时，`Required`、`Description` 等未点名键一律不出现；返回清单里的 `Description` 是查询输出属性，与参数声明中的同名元数据字段无关。
- `RefreshOptions` 可选且默认 `Never`；依赖栈外变化后的最新结果时显式设 `Always`。调用方点名该输入的外部参数时同样先绑定指定参数；未点名且允许固定取值时可直接写字面量，不要为默认 `Never` 生成未请求参数。改 `AccessGroupName` 是更换查询对象，不是给既有权限组改名；变更前核对消费查询结果的下游输出与资源。

## 栈更新时的刷新决策

- `Never`（默认）：资源栈更新时从不刷新数据源，结果停留在首次读取；权限组的规则或挂载点引用此后变化不会反映到返回值。
- `Always`：每次资源栈更新都重新读取当前事实。依据最新 `RuleCount`、`MountTargetCount` 做复用、迁移或下线决策时显式设置；只需一次性快照时保留默认。
- 刷新语义与[既有文件系统的配置核实与刷新策略](knowledge://clouds/aliyun/products/nas/filesystem-config-check.md)一致，不要假设栈更新会自动刷新查询结果。

## 输出引用与返回边界

输出经 `Fn::GetAtt` 逐项读取：第一项是模板中实际声明的查询资源逻辑 ID，第二项逐字取自本类型官方返回清单。例如读取规则数写作 `{"Fn::GetAtt": ["<查询逻辑 ID>", "RuleCount"]}`。调用方要求输出某个业务字段时，先把它映射到官方返回属性；本类型五个返回属性之外的名称不得出现在 `Fn::GetAtt` 第二项。不要用 `Ref` 引用数据源自身，也不要用输入参数回显代替返回值。

- `AccessGroupName`：权限组名称，核对查询对象与输出标识。
- `AccessGroupType`：权限组类型，常见取值 `Vpc`、`Classic`，用于与挂载点网络类型匹配核对；它与 `NetworkType` 分属不同资源，不能混用或互相替代。
- `RuleCount`：此权限组中包含的权限组规则数量，核对授权规模。
- `Description`：权限组描述信息，辅助确认对象用途。
- `MountTargetCount`：应用此权限组的挂载点数量；大于 0 表示仍有挂载点引用，且计数只反映查询时点。

本类型返回单对象属性清单。`DATASOURCE::NAS::AccessGroups` 返回 `AccessGroupNames` 名称列表与 `AccessGroups` 详情列表；本查询顶层没有这两个列表属性，详情列表内的字段也不是本数据源的顶层 `Fn::GetAtt` 属性。不要把创建输入、API/SDK 字段或列表查询字段套到本查询输出上。

## 逐项核对与报错分诊

1. Resources：查询资源 `Type` 为 `DATASOURCE::NAS::AccessGroup`（单对象），不是 `DATASOURCE::NAS::AccessGroups`（列表）；Properties 仅含本类型支持的输入。
2. Parameters：先按“资源属性名 → 调用方参数名 → `Ref` 目标”逐项建表核对；显式指定的参数名逐字一致；未指定输入按约定派生；同一属性无重复参数；必填 `AccessGroupName` 的参数为 String 且无默认值，且没有 `Required` 等未点名、仅前端显示且不参与验证的键。
3. 绑定：每个 Properties 属性的 `Ref` 目标与参数名逐项对应；没有把属性名误当参数名，也没有误用另一资源的输入。
4. Outputs：每个 `Fn::GetAtt` 第一项指向实际声明的查询资源逻辑 ID，第二项均在上述五个返回属性内；没有 `Ref` 数据源自身、输入回显或列表查询字段。
5. 复测：改绑定后同步复查下游输出；若再次出现输入或输出报错，按同类业务约束逐个资源重查，而不是只改报错的那一行。

输入参数报错时，逐个资源核对调用方的明确绑定、其余参数的命名规则、参数与 `Ref` 目标一致性、传入的确实是权限组名而不是文件系统 ID、挂载点域名或另一资源的输入，并回读参数定义，确认没有 `Required` 等未点名、仅前端显示且不参与验证的键。类型或输出报错时，分别核对创建与只读查询各自支持的返回属性，并确认没有混用单对象与列表查询。

## 操作判断

- 复用或切换挂载绑定时，先核对 `AccessGroupType` 与挂载点 `NetworkType` 匹配；不匹配时调整挂载或授权方案，查询本身不改变网络类型。
- `MountTargetCount` 大于 0 说明仍有挂载点引用；替换、删除或下线该组前先迁移挂载点绑定。默认 `Never` 时依据旧计数决策会误判。
- `RuleCount` 只说明规则数量；来源网段、读写与身份映射仍需按 `ALIYUN::NAS::AccessRule` 与入口页核对。
- 查询成功只说明核实事实，不代表客户端可挂载：仍须核对网络可达、协议客户端与权限规则。

## 官方资料

- `DATASOURCE::NAS::AccessGroup`：https://help.aliyun.com/zh/ros/developer-reference/datasource-nas-accessgroup
- `DATASOURCE::NAS::AccessGroups`（列表查询对照）：https://help.aliyun.com/zh/ros/developer-reference/datasource-nas-accessgroups
- `ALIYUN::NAS::AccessGroup`（创建输入与返回对照）：https://help.aliyun.com/zh/ros/developer-reference/aliyun-nas-accessgroup
- `ALIYUN::NAS::MountTarget`（挂载绑定与网络类型对照）：https://help.aliyun.com/zh/ros/developer-reference/aliyun-nas-mounttarget
- ROS Parameters 参数语法（`Default` 决定缺值报错、`Required` 仅前端显示）：https://help.aliyun.com/zh/ros/user-guide/overview-10
