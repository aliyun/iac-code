# 云数据库专属集群 MyBase（CDDC）产品入口

云数据库专属集群 MyBase 面向需要专属主机资源的数据库部署。ROS 编排中有两个常用入口：`ALIYUN::CDDC::MyBase` 创建专有版主机并输出主机实例与订单标识；`DATASOURCE::CDDC::DedicatedHostGroup` 按 ID 查询已有专属主机组。本目录结论只覆盖这两类 CDDC 资源，不约束模板中的其他资源。

## 核心选择

- **新购 MyBase 主机**：使用 `ALIYUN::CDDC::MyBase`。创建前先确定主机规格、数据库类型、预付费订购、VPC、交换机、可用区与安全组；该类型不是主机组创建资源。创建输入、可选能力与易错边界见 [MyBase 主机创建与主机组数据源查询](knowledge://clouds/aliyun/products/cddc/mybase-creation-and-datasource.md)。
- **复用已有主机组**：可由调用方直接提供主机组 ID，或用数据源查询后把 `DedicatedHostGroupId` 传入 MyBase。仅在主机挂接主机组时要求主机组先存在；属性引用可形成隐式依赖，确有顺序但没有属性引用时才使用 `DependsOn`。
- **调整已创建主机**：官方 [MyBase 属性表](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cddc-mybase) 当前将 `ECSClassList`、`Engine`、`PayType`、`Period`、`VpcId`、`VSwitchId`、`SecurityGroupId`、`ZoneId`、`AutoRenew` 及命名等属性标为“允许更新=否”；直接修改模板不能证明原位生效，还可能引发替换重建或重复购买风险。决策、保护与迁移路径见 [MyBase 配置变更与既有资源保护](knowledge://clouds/aliyun/products/cddc/mybase-configuration-change.md)。
- **只核对主机组信息**：使用 `DATASOURCE::CDDC::DedicatedHostGroup` 读取 `VpcId`、`ZoneIdList`、`Engine`、`HostNumber`、`InstanceNumber` 等输出；不要为了查询而创建新的 MyBase 主机。

## 资源指引

### `ALIYUN::CDDC::MyBase`

用于创建包年包月的专有版主机，适用场景是新购主机或按新配置另建主机。`DedicatedHostGroupId` 可选；挂接已有主机组时，主机组必须已存在或由同一模板的前置资源先创建。资源输出 `InstanceIds` 与 `OrderIds` 可用于引用主机实例和订单，但不证明库存、权限、配额、部署或运行健康。创建与依赖细节见 [MyBase 主机创建与主机组数据源查询](knowledge://clouds/aliyun/products/cddc/mybase-creation-and-datasource.md)，配置变更与既有资源保护见 [MyBase 配置变更与既有资源保护](knowledge://clouds/aliyun/products/cddc/mybase-configuration-change.md)。官方定义见 [ALIYUN::CDDC::MyBase 资源页](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cddc-mybase)。

### `DATASOURCE::CDDC::DedicatedHostGroup`

按必填的 `DedicatedHostGroupId` 查询已存在的专属主机组，是只读数据源，不创建、不修改也不删除主机组。它适合在创建 MyBase 前取回主机组 ID、网络、可用区、引擎和容量统计；`RefreshOptions` 只影响栈更新时数据源刷新行为。输出引用与类型匹配规则见 [MyBase 主机创建与主机组数据源查询](knowledge://clouds/aliyun/products/cddc/mybase-creation-and-datasource.md)。官方定义见 [DATASOURCE::CDDC::DedicatedHostGroup 数据源页](https://help.aliyun.com/zh/ros/developer-reference/datasource-cddc-dedicatedhostgroup)。

## 关键判断

- 核对顺序是目标 ROS 官方 schema 与属性表、对应产品操作文档、更改集或云侧事实；摘录截断、版本差异或口径冲突时保留“待确认”，不要把常见示例当作完整枚举或校验白名单。
- JSON 解析、结构核对和模板校验只能证明模板语法与已知属性约束基本合法，不能证明云端创建、替换、订单、迁移或运行结果。
- 既有主机的变更不能把创建必填项当作可更新能力；删除保留与资源栈策略只影响删除或更新保护，不改变官方“允许更新”结论。失败纠偏与核实边界见 [MyBase 配置变更与既有资源保护](knowledge://clouds/aliyun/products/cddc/mybase-configuration-change.md)。

## 官方来源

- `ALIYUN::CDDC::MyBase`：<https://help.aliyun.com/zh/ros/developer-reference/aliyun-cddc-mybase>
- `DATASOURCE::CDDC::DedicatedHostGroup`：<https://help.aliyun.com/zh/ros/developer-reference/datasource-cddc-dedicatedhostgroup>
