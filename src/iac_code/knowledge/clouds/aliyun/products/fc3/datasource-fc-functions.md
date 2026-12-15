# 查询旧版 FC 2.0 服务函数列表

返回[函数计算 FC / FC3 ROS 主入口](knowledge://clouds/aliyun/products/fc3/fc3.md)。`DATASOURCE::FC::Functions` 用于获取函数列表：在新资源栈中只读列出指定旧版 FC 2.0 服务下的既有函数，可按服务版本或别名与名称前缀缩小范围，并把函数名称或配置详情输出给盘点、迁移与改造决策。

## 先确认体系与查询目的

- 本类型属于 `DATASOURCE::FC`，查询对象是旧版 FC 2.0 `ALIYUN::FC::Service` 体系下的函数。旧版函数从属于 Service，必须用 `ServiceName` 定位服务，没有“只传函数名”的用法。
- FC3（`ALIYUN::FC3::*`）没有 Service 层级，函数是一级实体；本数据源不适用于 FC3 函数。不要按 FC3 思路省略 `ServiceName`，也不要把 FC3 字段或 FC API/SDK 请求参数写成 ROS 属性。体系差异见[函数计算版本差异](https://help.aliyun.com/zh/functioncompute/feature-updates-in-function-compute-3)。
- 它是只读查询，不创建、修改或删除既有函数，也不接管函数生命周期。若只是为了获取函数信息，不要在栈内声明 `ALIYUN::FC::Function` 或 `ALIYUN::FC3::Function`；声明函数管理资源会把既有函数纳入本栈创建或更新范围。发现缺口或确定改造方案后，再另行设计管理变更。
- 目标 Service 须在目标账号与地域中已存在，调用方须具备读取权限；模板与离线校验不能证明这些账号侧事实。旧版服务与函数的边界见[旧版 FC 服务、函数与版本发布](knowledge://clouds/aliyun/products/fc3/fc2-service-release.md)。

## 查询条件怎样选择

- `ServiceName`：String、必填，定位要查询的旧版服务；`Qualifier` 与 `Prefix` 只缩小范围，不替代服务定位。跨账号或跨地域时先确认传入的是目标范围内的服务名。
- `Qualifier`：String、可选，限定查询的服务版本或别名，可传版本 ID 或别名名称。官方文档未给出不传时的默认范围，需要固定版本或别名视角时显式传入，不猜补默认值。
- `Prefix`：String、可选，按函数名称前缀过滤：返回的函数名称必须以 `Prefix` 开头，不是包含或后缀匹配。例如 `Prefix` 为 `a` 时，只返回以 `a` 开头的函数名；不需要过滤时不写。
- `RefreshOptions`：String、可选，控制资源栈更新时数据源资源的刷新策略。官方有效值为 `Always` 与 `Never`，其中 `Never` 为默认值：更新堆栈时不刷新数据源资源；需要每次栈更新都取最新函数列表时，显式写 `Always`。

完整属性、返回字段与示例见[DATASOURCE::FC::Functions Schema](https://help.aliyun.com/zh/ros/developer-reference/datasource-fc-functions)。

## 模板内绑定与输出取用

- 先分清三个 `Functions`：`DATASOURCE::FC::Functions` 是 ROS 类型名，只写在 `Type`；返回属性 `Functions` 是函数详情列表，只用于 `Fn::GetAtt` 第二项；`Resources` 下的键是模板内资源逻辑 ID，由调用方为查询或导出对象命名。
- 需求常把调用方对象名与产品资源词写进同一句，先按角色分流：产品资源词只用于选定本类型，不是资源逻辑 ID，也不能充当外部输入参数名前缀；调用方给查询或导出对象起的名字才是资源逻辑 ID。对象叫 `Inventory` 时，`Resources` 资源键、`Fn::GetAtt` 第一项与外部输入参数名前缀同用 `Inventory`，`ServiceName` 的外部输入即 `InventoryServiceName`；输出键由需求单独指定，与资源键相互独立。
- 交付前把资源键、参数名前缀、`Fn::GetAtt` 第一项并排回读，三者须同源于调用方对象名；输出键正确不代表资源键与参数前缀也正确，若误用了类型名末段、返回属性名、被查询函数名或另一个资源的逻辑 ID，先修正资源键，再同步参数与输出引用，避免只改一处造成绑定错位。
- `ServiceName` 是本类型唯一必填输入，含义是旧版服务名。没有额外筛选或刷新要求时，不要为补足“必填属性”而添加 `Qualifier`、`Prefix` 或 `RefreshOptions`；三者只在需要限定版本或别名范围、缩小名称前缀范围或改变栈更新刷新策略时配置。输入绑定与查询目标应保持同一条链路，不要改用函数名、FC3 函数级标识或创建型函数资源的输入；完整属性定义见上方 Schema 链接。
- 读取列表时，`Fn::GetAtt` 第一项使用模板中实际声明的资源逻辑 ID，第二项只能是本类型返回属性：名称列表是 `FunctionNames`，详情列表是 `Functions`；详情项的内层字段（如 `FunctionName`）不是第二项取值。不要用 `Ref` 数据源资源代替列表，也不要把名称列表当作详情列表索引；通用引用语法见 [Fn::GetAtt](https://help.aliyun.com/zh/ros/user-guide/function-getatt)。
- 调用方指定的输出键只写在 `Outputs` 下，与资源逻辑 ID 是两个名字，不要互相顶替；本类型的查询输入就是上节的四个属性，`Description` 等说明性元数据不参与查询语义，是否写入以调用方明确要求为准。
- 若资源与输出需由同一交付开关控制，二者引用同一个已声明条件名；条件只控制是否创建或暴露资源，不改变本类型返回属性集合，通用语法见 [Conditions](https://help.aliyun.com/zh/ros/user-guide/conditions)。

## FunctionNames 与 Functions 怎样取用

两类返回属性的用途不同：

- `FunctionNames` 是函数的名称列表。只需要名称清单（例如盘点函数、筛出待迁移对象）时使用它。
- `Functions` 是函数详情列表。需要核对配置时使用，常见字段如 `FunctionName`、`FunctionId`、`Description`、`Runtime`、`Handler`、`Timeout`、`MemorySize`、`EnvironmentVariables` 等；完整字段、运行时取值与约束以官方返回数据表为准，不按 FC API 返回体推断，也不把摘录当完整枚举。

函数详情只反映查询时刻的配置，代码内容、权限与运行时可用性须另行验证。

## 空结果与刷新排查

查询为空或栈更新后列表未变化时，按以下顺序核对：

1. `ServiceName` 是否指向目标账号与地域中真实存在的旧版服务。
2. `Qualifier` 是否指向了不含目标函数的版本或别名。
3. `Prefix` 是否与实际函数名前缀不符：前缀过滤要求名称以 `Prefix` 开头，函数存在但名称不以该前缀开头时同样可能返回空。
4. `RefreshOptions` 是否需要 `Always`：默认 `Never` 不随堆栈更新刷新数据源，列表“未变化”可能是刷新策略而非库存变化。

空列表本身不等于模板结构错误，也不能证明服务下没有函数；查询到函数也不代表它已由当前栈管理。列表数量、顺序和是否存在由账号现状与刷新策略决定，不应硬编码列表索引或预设列表非空。不要为“修复”空结果而新增 Service 或 Function 管理资源；库存与权限须在账号侧核实。需要别名视角时另见[查询旧版 FC 服务别名](knowledge://clouds/aliyun/products/fc3/datasource-fc-aliases.md)。FC3 函数的创建、版本与附着配置见[FC3 函数配置与版本发布](knowledge://clouds/aliyun/products/fc3/fc3-function.md)。
