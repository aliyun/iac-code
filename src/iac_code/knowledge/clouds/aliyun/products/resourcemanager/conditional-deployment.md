# 按条件启用角色与资源组查询

产品入口与资源组选型见[阿里云资源管理（Resource Management）](knowledge://clouds/aliyun/products/resourcemanager/resourcemanager.md)「核心选型」。

## 何时采用

同一模板服务多环境，调用方用 `String` 环境参数（可用 `AllowedValues` 限定）决定是否创建角色、登记委派管理员或执行资源组查询；条件不成立的资源不创建、不执行。调用方未要求条件时不声明 `Conditions`，无需按本页排查。管控策略的条件创建与引用处置见[按条件创建管控策略](knowledge://clouds/aliyun/products/resourcemanager/control-policy-conditional.md)；委派管理员先定组织级归属、三项输出处置与防跨环境误登记见「委派管理员的条件启用与引用处置」。

资源组场景先分清目的：只传已有资源组 ID 时无需声明数据源，调用方直接传 ID；需要账号、状态、标签等元数据才查询，选型与属性见[查询已有资源组](knowledge://clouds/aliyun/products/resourcemanager/query-resource-group.md)「只传组 ID 与查询元数据」。元数据可能栈外变更时另按[资源组查询的刷新决策](knowledge://clouds/aliyun/products/resourcemanager/resource-group-refresh.md)核对栈更新是否取到最新值；条件为真而栈表现异常时按「条件启用资源组查询的故障分诊」分诊。

## 条件链与语义核对

逐环节核对，任一不一致可致条件永不成立或启用环境颠倒：

1. 调用方实际取值 → `Fn::Equals` 的比较字面量（`Ref` 环境参数）→ 字面量须在参数 `AllowedValues` 中，拼写、大小写一致。
2. 资源所挂 `Condition` 名与 `Conditions` 声明逐字一致，不另造同语义条件；调用方要求保留的条件与参数不因排查删除。
3. 名称一致仍须核语义：字面量须对应调用方要求启用该资源的环境（登记、创建或查询），挂成另一个合法条件会颠倒启用环境；资源与输出各挂不同条件时，先按启用语义判定哪方挂错并修正，再确认该环境跳过是否预期。

最短常见示例：

```json
"Conditions": {"IsProduction": {"Fn::Equals": [{"Ref": "Environment"}, "prod"]}}
```

控制参数误绑到业务属性的修正见[创建资源管理角色](knowledge://clouds/aliyun/products/resourcemanager/create-role.md)「调用方绑定与引用一致性」。

## 下游引用处置：角色

被跳过资源的 `Ref`/`Fn::GetAtt` 引用项须携带与该资源同名且启用语义正确的 `Condition`，否则栈失败。

1. **全模板引用清单**：查 `Fn::GetAtt` 第一元素为该角色逻辑 ID 的表达式与直接 `Ref` 该角色的位置，覆盖其他资源 Properties 与全部 Outputs；逐项记录引用属性（`Arn`、`RoleId`、`RoleName` 等）、位置与条件状态（同条件/无条件/不同条件）。
2. **逐项择一处置并记录理由**，不同引用项可不同：
   - 同条件跳过：引用项只在新建角色的环境才有意义时一并跳过；被跳过角色自身的下游引用继续按清单追查，避免失败点后移。
   - 复用既有角色：该环境也必须存在且本就复用栈外角色时，由调用方经专用输入参数传入既有标识，引用处改为 `{"Ref": "<参数名>"}`。`Arn` 与 `RoleId` 不可互替，需要哪种与调用方确认；该参数不得挪用新建角色的 `RoleName`（角色名，不是 `Arn`/`RoleId`）或其他资源输入（含资源组 ID）；既有角色须实际存在、可被预期主体扮演，既有授权覆盖下游所需操作与范围（云端核实）。
   - 随环境切换：需在新建角色输出与既有标识间切换时，条件函数写法官方摘录未确认，先查[ROS 条件（Conditions）官方文档](https://help.aliyun.com/zh/ros/user-guide/conditions)，不臆造函数或取值。
   两分支均保留角色自身条件，不为消错删条件或强行创建。
3. **修正后重扫**：按第 1 步清单逐项确认处置已落地、无遗漏；实际创建与输出以栈事件和返回为准。

先完成标识引用处置，再判断授权：新建与复用都不得仅凭标识可引用视为权限等价，按[核对角色授权就绪](knowledge://clouds/aliyun/products/resourcemanager/role-authorization.md)逐分支核对受信主体、操作、范围、授权来源与状态。

## 下游引用处置：资源组查询

对被跳过的 `DATASOURCE::ResourceManager::ResourceGroup`，同样先做全模板引用清单（覆盖其他资源 Properties 与全部 Outputs），再按引用目的分流：

- 只需资源组 ID：复用为该组 ID 声明的专用输入参数，引用处用 `{"Ref": "<参数名>"}`；参数名调用方点名时逐字保留，未点名时按资源逻辑 ID 拼接属性原名的约定命名（见[查询已有资源组](knowledge://clouds/aliyun/products/resourcemanager/query-resource-group.md)「调用方绑定与输出核对」）。下游输出/资源本身被条件控制时按调用方要求保持条件关联；不引用被跳过数据源的 `ResourceGroupId` 返回值，不挪用角色 `RoleId`/`Arn`。
- 需要组元数据（`AccountId`、`Status`、`RegionStatuses`、`Name`、`DisplayName`、`CreateDate`、`Tags`）：引用项携带与数据源同名且启用语义正确的 `Condition`，随查询一起跳过；该环境确实仍需元数据时不跳过查询或改用已核来源，不留无条件 `Fn::GetAtt`，也不得改用角色输出替代。需要标签时另核 `IncludeTags`；刷新边界（默认 `Never`，需最新值才显式 `Always`）见[资源组查询的刷新决策](knowledge://clouds/aliyun/products/resourcemanager/resource-group-refresh.md)，取值语义见[查询已有资源组](knowledge://clouds/aliyun/products/resourcemanager/query-resource-group.md)「依赖与配置判断」「输出与引用」。
- 角色与查询各自核对返回属性：数据源返回组元数据，`RoleId`、`Arn` 属于角色；组 ID 与组元数据的区分见[查询已有资源组](knowledge://clouds/aliyun/products/resourcemanager/query-resource-group.md)「只传组 ID 与查询元数据」。

依据：[ALIYUN::ResourceManager::Role 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-resourcemanager-role) 与[DATASOURCE::ResourceManager::ResourceGroup 资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-resourcemanager-resourcegroup) 的 `Fn::GetAtt` 返回值。

## 委派管理员的条件启用与引用处置

字段、输出与输入绑定见[字段核对](knowledge://clouds/aliyun/products/resourcemanager/register-delegated-administrator.md)；管理账号、可信服务核实入口与移除影响见[能力边界](knowledge://clouds/aliyun/products/resourcemanager/delegated-administrator-capabilities.md)；既有委派保护见[迁移保护](knowledge://clouds/aliyun/products/resourcemanager/migrate-delegated-administrator.md)。

先定归属再挂条件：委派是资源目录组织级登记，多环境共用同一组织时优先由集中治理栈管理，环境栈改用调用方传入的已核实值；确需本模板承担时，比较字面量只命中唯一治理环境，避免多栈重复登记同一组合（同组合已存在不推定幂等）。

条件链沿用「条件链与语义核对」：给定环境取值先判定应登记还是应跳过；预期启用却为假，按链路核对是否挂错条件。跳过只表示本栈未发起登记，不改变产品侧委派状态：不能把无输出当作不存在或已解除，存在性由管理账号在可信服务页核实。

条件为假时逐项处置 `AccountId`、`ServicePrincipal`、`DelegationEnabledTime` 三项返回值：

1. **全模板引用清单**：查 `Fn::GetAtt` 第一元素为该资源逻辑 ID 的表达式与直接 `Ref` 该资源的位置（`Ref` 语义未核实），覆盖其他资源属性与全部 Outputs，逐项记录引用属性、位置与条件状态（同条件/无条件/不同条件）。
2. **逐项择一并记录理由**：仅治理环境有意义的引用与资源同条件跳过；非治理环境仍需的值改用调用方专用输入传入已核实值，账号 ID 与服务标识不互替，也不挪用本资源创建输入或其他资源输出。`DelegationEnabledTime` 只能来自实际登记返回或已核实记录，不得用新登记时间或猜测值替代；可信服务页未给出实际值时标「未核实」并保持跳过。
3. **不为补输出删条件或改永真**：这会让非治理环境栈也发起组织级登记，造成跨环境误登记；确需随环境切换时，条件函数写法先查[ROS 条件（Conditions）官方文档](https://help.aliyun.com/zh/ros/user-guide/conditions)，不臆造。

依据：[ALIYUN::ResourceManager::DelegatedAdministrator 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-resourcemanager-delegatedadministrator)（必填属性与 `Fn::GetAtt` 返回值）；管理账号与可信服务核实入口见能力页。

## 条件启用资源组查询的故障分诊

条件应为真而栈表现异常时，先按数据源逻辑 ID 的栈事件与条件实际取值（按「条件链与语义核对」核出，不凭环境名或模板写法推断）分三态；执行失败不是预期跳过。每态逐项记录证据与来源：条件实际取值取自调用方或栈参数，是否执行与失败点取自栈事件，绑定写法取自模板文本，组存在且可读取自云端控制台/API 或调用方证据，元数据新旧取自查询时点与刷新策略；任一项无证据即标「未核实」并保守处置。

- **未执行**：栈事件无该数据源查询记录或显示跳过。条件实际为假且该环境本就应跳过属预期，引用走「下游引用处置：资源组查询」；预期启用却为假，按「条件链与语义核对」核 `Condition` 名与启用语义、实际取值、比较字面量及 `AllowedValues` 拼写大小写。条件为真却无执行记录，标「未核实」并复核栈事件与条件绑定，不直接改模板。
- **执行失败**：条件为真且栈事件显示失败。失败落在下游资源/输出时按「下游引用处置：资源组查询」核条件与引用，不改数据源；属数据源自身失败时，先核 `ResourceGroupId` 与调用方目标组一致（明确绑定逐字保留，未点名参数按命名规则核对，不误绑控制开关或挪用另一资源输入），再核传入值是资源组 ID 本身而非 `Name`、`DisplayName` 或角色标识（长度约束见[查询已有资源组](knowledge://clouds/aliyun/products/resourcemanager/query-resource-group.md)「依赖与配置判断」），最后以云端控制台/API 或调用方证据核实目标组存在且当前身份可读；证据不足标「未核实」，不臆断失败原因。
- **已执行但值异常**：条件为真且查询成功，但下游元数据不符预期。先核 `Fn::GetAtt` 指向该数据源逻辑 ID 并读取实际返回属性，不直接引用数据源自身，创建类与只读查询返回属性不互用；缺 `Tags` 核 `IncludeTags`，值过期核 `RefreshOptions` 与上次查询时点，账号、显示名不符核是否绑错组，状态不符按 `Fn::GetAtt` 第二元素分清 `Status` 与 `RegionStatuses`；输出未生成或为空先核输出自身条件是否随查询启用。读错属性、绑错组与值过期分别记录，不由其一推断其余。

三态均禁止：为消错删除条件、改成永真/永假或随意改挂；把只读查询换成创建类资源强行建组；硬编码或臆造账号、状态、标签等元数据。已证实条件名或启用语义挂错时，按「条件链与语义核对」修正并保留调用方要求的启用语义；证据不足时保留条件、绑定与引用现状。

依据：[DATASOURCE::ResourceManager::ResourceGroup 资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-resourcemanager-resourcegroup)（只读查询语义、输入约束与返回属性）；条件链与引用处置复用本页。
