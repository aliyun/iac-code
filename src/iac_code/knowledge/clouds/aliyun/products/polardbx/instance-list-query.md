# PolarDB-X 1.0 实例清单只读查询决策

本页面向 PolarDB-X 1.0（DRDS）实例已由控制台、前置流程或其他栈管理、调用方只掌握部分实例条件、模板需要引用既有实例 ID 或实例属性做输出与下游绑定的场景，处理 `DATASOURCE::DRDS::DrdsInstances` 的查询/管理分流、可选筛选、栈更新刷新与 `InstanceIds`/`Instances` 输出选择。产品入口见 [PolarDB-X 产品入口](knowledge://clouds/aliyun/products/polardbx/polardbx.md)。字段、取值与返回属性依据 [`DATASOURCE::DRDS::DrdsInstances` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-drds-drdsinstances)。

## 何时采用与资源分流

- **只读盘点或引用既有实例**：实例已存在，本栈只要实例 ID、规格、角色、网络等清单信息用于输出、下游绑定或交接清单。本数据源不创建、不修改、不删除实例，也不接管实例、数据库或账号生命周期。
- **本栈要在 1.0 实例上建库**：先取得可用的 `DrdsInstanceId`，再走 `ALIYUN::DRDS::DrdsDB`；实例 ID 已知时不必先查询清单。建库字段、时序与依赖见[数据库创建与查询操作决策](knowledge://clouds/aliyun/products/polardbx/database-operations.md)。若要从返回列表取出单个 ID，先确认调用方指定的选择方式；官方未说明排序、索引或唯一性语义，不凭 `InstanceIds` 推断列表可当单个字符串使用。
- **要创建实例级账号或授权**：实例 ID 明确后走 `ALIYUN::DRDS::Account`，必填、授权与可更新性见[账号创建与变更可行性](knowledge://clouds/aliyun/products/polardbx/account-update-decisions.md)。本数据源不返回账号权限配置，也不用它补配账号。
- **要创建、变配、释放实例或升级实例形态**：不是本数据源职责；不能用 `RefreshOptions: Always`、筛选条件或输出引用替代实例生命周期操作。先定位实例侧资源或操作文档并核实支持性，再决定是否进入本页。
- **查询数据库对象或代际未核实**：查 1.0 库走 `DATASOURCE::DRDS::DrdsDB`，查 2.0 数据库清单走 `DATASOURCE::PolarDBX::Databases`；实例清单与数据库清单是两层查询，返回字段不互相顶替。目标实例不存在或代际未核实时停手，不用 2.0 数据库资源的 `DBInstanceId` 顶替 1.0 的 `DrdsInstanceId`，也不把本资源返回字段接到 2.0 资源输入上；两代实例、标识与对象路径不互套。

## 可选筛选输入与取值

官方属性表把 `Type`、`Description`、`ResourceGroupId`、`RefreshOptions` 都标为 String、可选、允许更新；本数据源没有必填输入。不要为“补必填属性”添加官方未列字段，也不要把可选筛选当成必须传入的部署字段。

| 输入 | 何时填写 | 判定边界 |
| --- | --- | --- |
| `Type` | 调用方明确只要共享或专享实例时填写 | 官方输入取值为 `0`（共享实例）与 `1`（专享实例）；属性类型是 String，参数不要因取值形似数字改成 Number。业务要两类都查或未定型时省略，不补默认值。 |
| `Description` | 调用方已给出实例描述且清单要按该条件收窄时填写 | 它是查询条件，不是实例 ID、输出回显或资源说明字段，也不创建或修改实例描述；官方未说明精确/模糊匹配、空值与空结果行为，未核实前不推断。 |
| `ResourceGroupId` | 清单必须限定在某个资源组时填写 | 它不替代实例 ID、地域或可用区，也不用于推导账号权限或实例归属；资源组之外是否返回、空结果如何处理官方未说明。 |
| `RefreshOptions` | 栈更新后下游需要最新实例清单时填写 | 不是业务筛选条件；取值与刷新判定见下节。 |

- 筛选值必须来自调用方或已核实来源：业务确实需要某条件但调用方未提供时停手核实，不用相似字段、返回枚举或资源逻辑 ID 顶替。多个筛选同时填写时按官方资源定义提交；省略可选筛选只表示未提交该条件，组合结果与空结果语义官方未说明，不据此推断“省略即全量”，也不凭空补默认值。
- **输入 `Type` 与返回项 `Type` 不互套**：输入侧用 `0`/`1` 表示共享/专享实例；返回详情里的 `Type` 用 `PUBLIC`/`PRIVATE` 表示共享/独享实例。`0` 对应 `PUBLIC`、`1` 对应 `PRIVATE` 只是同一资源内输入与返回字段的口径对照，不是同一属性的可用输入值。不要互相回填或共用同一套取值。`Description`、`ResourceGroupId` 输入与同名返回字段也分属查询条件与查询结果，输出一律经 `Fn::GetAtt` 读返回属性，不用输入参数回显。
- `Type` 也不与 `ALIYUN::DRDS::DrdsDB` 的拆分方式 `Type`（`HORIZONTAL`/`VERTICAL`）或存储实例 `DbInstType`（`RDS`/`POLARDB`）互换；逐个资源按各自官方定义核对。
- 筛选由外部输入传入时保持属性级参数化并按官方属性类型接入；本页判定业务取值与填写时机，不规定调用方的通用参数命名。

## 栈更新刷新取值

`RefreshOptions` 官方取值为 `Never`（默认值）与 `Always`，语义限于资源栈更新时是否刷新该数据源资源：

- 下游只用既有实例 ID 等稳定标识，或不要求本次栈更新后的新清单：省略 `RefreshOptions` 或取 `Never`，不为“保险”补显式默认值。默认 `Never` 表示栈更新不重查，输出沿用既有查询结果。
- 实例清单可能在控制台或其他栈变化，且本次栈更新后下游要最新 ID、规格、角色或网络信息：显式取 `Always`。栈更新成功本身不证明已重查，需回读输出并与实例管理方核对。
- **只改 `Type`、`Description`、`ResourceGroupId` 查询条件而仍为默认 `Never` 时，不因“允许更新”推断会重新查询**；确需按新条件取新清单，取 `Always` 后提交栈更新并复核。
- `Always` 只控制该数据源在栈更新时刷新查询，不是实时同步、定时刷新、实例写入或下游变更开关；两次栈更新之间的实例变化不会自动反映到输出。取值由外部输入传入时保持参数化，本页只判定该传哪个值。
- 通用刷新复核、`Never` 下旧值预期与更新前后比对见[只读查询刷新策略与输出复核](knowledge://clouds/aliyun/products/polardbx/datasource-refresh-decisions.md)；该页以 `DATASOURCE::DRDS::DrdsDB` 为主对象，本资源官方刷新语义同为 `Never`/`Always`。

## ID 与详情输出选择

下游经 `Fn::GetAtt` 读取返回属性，不 `Ref` 数据源资源自身、不回显输入参数，也不把资源逻辑 ID 或类型名当返回属性。官方返回值为 `InstanceIds`（实例 ID 列表）与 `Instances`（实例详情列表），均为 List。

- **只要实例 ID**：选 `InstanceIds`。适用于把既有 DRDS 实例 ID 交给 `ALIYUN::DRDS::DrdsDB` 的 `DrdsInstanceId`、账号资源的实例标识或其他下游绑定。不要为了“更完整”改用详情列表，也不要从 `Description`、`ResourceGroupId`、资源逻辑 ID 或其他返回 ID 字段推导本列表的实例 ID。
- **需要实例属性**：选 `Instances`。适用于要按规格、角色、网络、状态、版本或资源组做下游判断。官方已列详情字段包括：`DrdsInstanceId`、`InstanceSpec`、`InstanceSeries`、`MasterInstanceId`、`ReadOnlyDBInstanceIds`、`Label`、`Version`、`VersionAction`、`Type`、`Status`、`Description`、`InstRole`、`RegionId`、`ZoneId`、`ResourceGroupId`、`OrderInstanceId`、`CommodityCode`、`ExpireDate`、`CreateTime`、`VpcCloudInstanceId`、`Vips`、`MachineType`、`NetworkType`。详情输出只用这些官方已列字段；字段内部结构、排序与更完整语义以[官方返回值说明](https://help.aliyun.com/zh/ros/developer-reference/datasource-drds-drdsinstances)为准。
- **两个列表都要时**：按下游引用分别读取两个返回属性；不合并成自造字段，也不假设二者排序或元素选择一致。
- **单实例选择未核实时停手**：两个返回值都是 List；官方未给出排序、索引、分页或“取第一条”的语义。下游要求单个实例 ID 或单项详情时，调用方必须给出选择条件或规则；未给出前不凭列表位置挑值。主从角色判定、`DrdsInstanceId` 与 `MasterInstanceId`/`OrderInstanceId` 误用排查见[实例主从角色与 ID 选择排查](knowledge://clouds/aliyun/products/polardbx/instance-role-id-troubleshooting.md)。
- **已列枚举只按官方释义用**：返回详情中的 `Type` 为 `PUBLIC`/`PRIVATE`；`Label` 官方列出 `NORMAL`/`HA`/`VPC`，`InstRole` 列出 `MASTER`/`SLAVE`/`SLAVE_FLOW`，`NetworkType` 列出 `CLASSIC`/`VPC`，`MachineType` 列出 `ecs`。这些是返回详情字段，不是本数据源输入筛选，不与输入 `Type` 的 `0`/`1` 互相替换。
- **查询结果不是运行验收**：实例 ID、规格、状态或 `Vips` 只能作为清单返回值使用，不证明实例健康、可连接、账号有权限或下游业务可用；空结果的业务含义官方未说明，不据此断言实例不存在或资源不受支持。

## 参数层与未决边界

- 调用方把筛选交给模板参数时，参数类型跟随资源属性：`Type`、`Description`、`ResourceGroupId`、`RefreshOptions` 都是 String。业务只允许专享实例时，`Type` 参数仍为 String，取值 `"1"`，不是 Number `1`。
- “无默认值的必填参数”用不写 `Default` 表达，ROS 在未传值时报错；`Required` 只影响控制台前端展示、不影响参数验证，除非调用方明确点名该键或需要控制台展示元数据，否则不写（[ROS 模板参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。
- 官方未列的输入、返回字段与行为不推断为不存在或不受支持；需核对时查[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-drds-drdsinstances)或实时 `GetResourceType`，并按[官方资料核对与未决边界](knowledge://clouds/aliyun/products/polardbx/lookup-order-and-retry.md)保留差异。官方正文未说明的细节还包括 `Description`/`ResourceGroupId` 匹配方式、空结果、分页、列表排序、详情子结构与 `Vips` 元素结构。
- 提交前自查逐项说明：为什么只读查询而不是建库、配账号或接管实例；每个筛选是否来自调用方且取值依据是什么；刷新为何取默认 `Never` 或 `Always`；输出选 `InstanceIds` 还是 `Instances` 并引用官方返回属性；未核实的代际、筛选语义或单选方式是否已停手。

## 容易踩什么坑

- **把只读清单写成实例管理**：数据源不创建实例、网络、存储、账号或库；`RefreshOptions: Always` 也不会把查询变成创建或变更动作。
- **输入与输出 `Type` 混用**：输入筛选是 `0`/`1`，返回详情是 `PUBLIC`/`PRIVATE`；不要互相回填或共用同一套取值，也不要与 DrdsDB 的拆分 `Type`、存储 `DbInstType` 混淆。
- **为了补必填加字段**：本数据源没有必填输入；`DrdsInstanceId`、`DBInstanceId`、`Label`、`InstRole`、`NetworkType` 等不是官方输入筛选。
- **ID 与详情误选**：只要 ID 却读 `Instances` 增加耦合；需要规格/角色/网络却读 `InstanceIds` 拿不到字段；或引用官方未列字段、`Ref` 数据源、回显输入参数。
- **默认刷新误判**：省略 `RefreshOptions` 即默认 `Never`，栈更新不重查；需要新清单必须显式 `Always` 并复核输出；把 `Always` 当实时同步。
- **跨代互套**：把 1.0 `DrdsInstanceId`/详情字段接到 2.0 资源，或反向把 2.0 `DBInstanceId` 当 DRDS 实例标识。
- **过度断言**：把查询成功、非空清单或返回状态当实例健康、权限或连接性证明；把未说明的排序/分页/空结果当选择规则。

返回 [PolarDB-X 产品入口](knowledge://clouds/aliyun/products/polardbx/polardbx.md)。
