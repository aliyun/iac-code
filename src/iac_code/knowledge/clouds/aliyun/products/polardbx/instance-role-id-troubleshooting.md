# PolarDB-X 1.0 实例主从角色与 ID 选择排查

本页处理 `DATASOURCE::DRDS::DrdsInstances` 返回多条 1.0（DRDS）实例时，下游绑错主从实例或误用 ID 字段的问题：需要主实例却取到只读条目、把 `MasterInstanceId`/`OrderInstanceId` 当作当前实例 ID、或按列表位置取单值。查询筛选、刷新与 `InstanceIds`/`Instances` 的通用选择见[DRDS 实例清单只读查询决策](knowledge://clouds/aliyun/products/polardbx/instance-list-query.md)。产品入口见[PolarDB-X 产品入口](knowledge://clouds/aliyun/products/polardbx/polardbx.md)。字段与返回项依据[`DATASOURCE::DRDS::DrdsInstances` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-drds-drdsinstances)。本页结论只适用于该数据源；`DATASOURCE::DRDS::DrdsDB` 也返回 `InstRole`，但同名不共享释义，另按[该资源官方定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-drds-drdsdb)核对。

## 何时采用与症状入口

- 清单返回多条实例，而下游只要一个实例 ID 或单项详情，并明确要求主实例或只读实例。
- 下游写入型或管理型绑定疑似指向只读实例：例如调用方明确建库、账号授权或业务写入路径要主实例，模板却选中非主条目。
- 对账发现下游 ID 与目标实例不一致，或模板把 `MasterInstanceId`、`OrderInstanceId`、`ReadOnlyDBInstanceIds`、`VpcCloudInstanceId` 当作 `DrdsInstanceId` 使用。
- 输入筛选收到非官方取值，或输出引用报类型/属性错误：先按本页与[官方资料核对与未决边界](knowledge://clouds/aliyun/products/polardbx/lookup-order-and-retry.md)分流，不在错误结果上继续推断。

本数据源仍为只读查询；本页不创建、变更或释放实例，也不接管实例生命周期。实例运行状态、连接失败与权限报错的处理不在本页，需向实例管理方或对应产品资料核实。

## 角色判定与候选收敛

- 角色只从 `Instances` 详情项的 `InstRole` 判定。官方返回值列出 `MASTER`（主实例）、`SLAVE`（分析型只读实例）、`SLAVE_FLOW`（并发型只读实例）；`InstanceIds` 列表本身不含角色。
- **需要主实例**：仅把 `InstRole=MASTER` 的详情项作为候选；调用方条件筛出恰好一项且字段完整时，取该条的 `DrdsInstanceId`。候选为 0 项或多于一项、`InstRole` 缺失或取值未核实时停手，不取“最像主实例”的一项。
- **需要只读实例**：候选限于 `InstRole` 为 `SLAVE`/`SLAVE_FLOW` 的条目，仍取命中条目的 `DrdsInstanceId`；分析型与并发型由调用方按业务负载指定，本页不替调用方选择。
- **角色与 ID 同条目核对**：先在同一条详情项内判定 `InstRole`，再取该条 `DrdsInstanceId`；不要在一条上判角色、又按另一条的 ID 或列表位置取值。
- **两个输出不按索引配对**：`InstanceIds` 与 `Instances` 都是 List，官方未说明排序、索引或一一对应关系。需要角色判定时读 `Instances`，确定唯一命中条目后引用其 `DrdsInstanceId`，不用 `InstanceIds` 的第 N 项去配 `Instances` 的第 N 项。

## ID 字段边界与下游绑定

- `DrdsInstanceId`：官方列为“实例ID”，是当前详情项的实例标识；绑定下游前仍按上文完成角色与唯一性判定。
- `MasterInstanceId`：官方列为“主实例ID”；未核对它与当前目标实例或当前详情项的对应关系前，不得替代当前条目的 `DrdsInstanceId` 交给下游。
- `OrderInstanceId`：官方列为“购买的实例ID”，属于购买/订单口径；未核实用途前不当作实例绑定口径。
- `ReadOnlyDBInstanceIds`、`VpcCloudInstanceId` 等带限定词的 ID 字段各有官方释义，不因名称含 ID 就互相顶替；用途未明时停手并核对官方返回值说明。
- `InstanceIds` 是实例 ID 列表，不是单个字符串，也不按位置反推 `Instances` 某条详情。
- `RefreshOptions` 只决定栈更新时是否重查清单；角色或 ID 字段本身选错时，反复刷新不修正绑定，先改选择条件与引用。
- 下游字段名逐资源核对：`ALIYUN::DRDS::DrdsDB` 绑定实例用 `DrdsInstanceId`，建库依赖见[数据库创建与查询操作决策](knowledge://clouds/aliyun/products/polardbx/database-operations.md)；`ALIYUN::DRDS::Account` 用 `InstanceId`，见[账号创建与变更可行性](knowledge://clouds/aliyun/products/polardbx/account-update-decisions.md)；不要把 2.0 资源的 `DBInstanceId` 当 1.0 实例标识。字段名相似不等于可互填。

## 停手条件与禁止推断

任一命中即停手，向调用方或实例管理方核实选择条件，不继续挑值或提交绑定：

- 详情项缺失 `InstRole`，或角色取值未在官方列出释义内核实。
- 按调用方条件筛出多个主实例候选、主实例候选为 0，或调用方未指明主/只读与唯一选择条件。
- 只读实例类型、多项只读候选或取舍规则未指明。
- 拟用 `MasterInstanceId`、`OrderInstanceId`、`VpcCloudInstanceId`、`ReadOnlyDBInstanceIds` 替代当前实例 ID 而未核实。
- 依赖 `InstanceIds` 与 `Instances` 的索引配对、列表顺序、`Label` 或 `Status` 做主从/健康判定。
- 目标实例代际、资源输入名或下游绑定字段未核实。

不要用以下方式推断主从与健康：

- 不按 `Instances`/`InstanceIds` 的列表顺序、第一条或任意索引推断主实例。
- 不用 `Label` 推断角色：官方摘录列出 `NORMAL`/`HA`/`VPC` 等实例标签取值，完整语义以官方返回值说明为准，它们不是主从判据。
- 不用 `Status` 推断健康或可用性：官方该返回项未给取值枚举，需查官方完整定义或向实例管理方核实。
- 不把查询成功、非空清单或某 ID 存在当作实例健康、可连接或权限证明。

## 输入误绑与输出错误分流

- 本资源输入 `Type` 的官方语义是实例类型筛选，属性类型为 String，官方取值为 `0`（共享实例）与 `1`（专享实例）。发现无关业务开关值进入该筛选时，先固定调用方明确绑定的目标类型、属性名与取值，不猜值、不把 `"1"` 改成 Number；再逐项核对参数命名、类型与下游引用，并检查是否误用另一资源输入，例如 `ALIYUN::DRDS::DrdsDB` 的拆分 `Type`/`DbInstType`、`ALIYUN::DRDS::Account` 的 `InstanceId` 或 2.0 资源的 `DBInstanceId`。通用逐资源核对顺序见[官方资料核对与未决边界](knowledge://clouds/aliyun/products/polardbx/lookup-order-and-retry.md)。
- 出现类型或输出错误时，先分清创建资源与只读查询各自支持的返回属性。本数据源官方输出为 `InstanceIds`/`Instances`；`ALIYUN::DRDS::DrdsDB` 创建资源官方未列 `Fn::GetAtt` 返回，读库属性走 `DATASOURCE::DRDS::DrdsDB`。`Fn::GetAtt` 属性名以对应资源官方返回值说明为准；重试、刷新或改用 `Ref` 不会新增官方未列返回属性。

## 提交前自查

逐项写明角色判定依据（哪个详情项的 `InstRole`）、ID 选择结果（取哪一条的 `DrdsInstanceId`）、为何没有用 `MasterInstanceId`/`OrderInstanceId`/列表顺序/`Label`/`Status` 代替判定、停手条件与未决点，并保留产品入口与本专题的互链。

返回 [PolarDB-X 产品入口](knowledge://clouds/aliyun/products/polardbx/polardbx.md)。
