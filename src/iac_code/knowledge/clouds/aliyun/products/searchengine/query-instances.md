# 查询模板报错排查（DATASOURCE::SearchEngine::Instances）

返回[产品入口](knowledge://clouds/aliyun/products/searchengine/searchengine.md)。写或改查询模板、确认类型名与输入/输出属性名用入口即可，不必读本页；本页用于入口分诊仍定位不到的报错、引用错位、「实例已变更但输出未变」，以及参数元数据与缺值校验细节。字段清单、参数绑定与刷新触发以入口为准，完整定义与可运行示例见[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-searchengine-instances#concept-5dc1ec6)；缺项用该文档或 ROS `GetResourceType` 指定本类型复核，勿把其他产品页面的同名字段当本资源依据。实际返回后的接入放行按[实例列表基数与目标身份核对](knowledge://clouds/aliyun/products/searchengine/instance-list-target-identity.md)，静态模板不替代该核对。

## 引用与声明的易错边界

- 数据源声明在 `Resources` 段、可挂 `Condition`，`Fn::GetAtt` 以数据源逻辑 ID 为目标（见入口「资源选型」与[数据源资源](https://help.aliyun.com/zh/ros/user-guide/data-source-resources)）；不要另设根级 `DataSources` 段，也不要写进 `Parameters`/`Outputs`。
- 把类型名当资源声明键会让资源声明与 `Fn::GetAtt` 目标错位，两层同名还会掩盖错位；回读时分别核对资源声明键、属性键与引用目标。`Properties` 键保持官方属性名，`Ref` 目标写实际供值的参数。调用方点名属性键、要求增设入口参数或规定取值约束，都不等于指定参数条目名；只有明确给出参数名才照用。未单独命名且约定“资源逻辑 ID + 属性原名”时，参数条目名必须直接拼接，`Ref` 指向拼接后的参数。落笔后逐资源按“参数条目名 → 属性键 → `Ref` 目标 → 下游 `Fn::GetAtt`”回读，检查是否误用另一资源输入；专用参数已供给某属性时，不再新建裸属性名参数。
- 不要把 `ALIYUN::SearchEngine::Instance` 的创建属性（如 `VpcId`、`VSwitchId`、`QrsSpec`）当查询过滤条件；过滤键选择见入口「资源选型」。
- 不要据输出把输入参数写成 Json 或列表类型：三个输入官方类型均 String，`InstanceIds`/`Instances` 列表是输出不是输入类型（见入口「资源选型」）。数据源没有单实例标量输出（`InstanceId` 是输入不是输出）；下游要单个实例时，用已按[实例列表基数与目标身份核对](knowledge://clouds/aliyun/products/searchengine/instance-list-target-identity.md)确认的目标实例 ID（通常就是调用方传入的查询输入），不按下标从 `InstanceIds`/`Instances` 取项——官方未说明排序，下标不稳定。`Outputs` 暴露查询结果时用资源返回属性，不用输入参数替代。
- 详情字段先定位到 `Instances` 列表项再核对，勿把整列表当单个实例；返回字段含义见官方资源文档返回数据说明。
- 输入参数或输出引用报错时按入口分诊第 1 步逐个资源回读：属性键、`Ref` 目标、参数名/类型、下游 `Fn::GetAtt`，确认没有误用另一资源的输入或输出。缺值校验靠「未传参且无 `Default`」；`Required` 只是展示元数据，资源属性必填不转化为参数必填，仅调用方点名该键时才写（无 `Default` 的 String 供值参数与未点名键不加的规则见入口）。

## 创建与只读查询的返回属性对照

类型/属性报错先确认目标类型，再按入口「资源选型」核对各自支持的返回属性（[创建资源官方文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-searchengine-instance#concept-af82769)、[数据源官方文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-searchengine-instances#concept-5dc1ec6)）：创建资源 `Fn::GetAtt` 只支持 `InstanceId`、`Endpoint`，连接地址只能取本资源的 `Endpoint`；数据源只支持 `InstanceIds`、`Instances`，`InstanceId` 是其输入不是输出。两类属性名不可互换：不要把 `InstanceId` 当数据源输出名，也不要把 `InstanceIds` 当创建资源输出名。从列表取某一个实例 ID 须先按目标 ID 定位，见[实例列表基数与目标身份核对](knowledge://clouds/aliyun/products/searchengine/instance-list-target-identity.md)。

## 「实例已变更但输出未变」排查

刷新触发以入口「是否声明数据源」表为准，本页只给排查顺序与停止边界（字段语义见[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-searchengine-instances#concept-5dc1ec6)）：

- 先按入口分诊排除条件未启用、绑定/取值错误与基数/身份问题，再确认实例状态本身。
- 刷新不是通用修复：不能修复实例状态、变配或消歧，不改变返回基数与目标身份判定，不能替代[实例列表基数与目标身份核对](knowledge://clouds/aliyun/products/searchengine/instance-list-target-identity.md)。
- `RefreshOptions` 的官方 schema `AllowedValues` 完整取值为 `Always`、`Never`，要求按 ASCII 升序排列时也依此顺序；其他取值属配置错误，与刷新语义或实例状态无关。
- 三个输入官方标注「允许更新：是」，修正过滤键或刷新策略属数据源自身的更新；是否因此重查官方未说明，不要假定默认策略下旧返回已更新。重查前置与停止边界见「实例列表基数与目标身份核对」页「重查的前置条件与停止边界」；创建属性不可原地更新的后果见[配置迁移与既有实例保护](knowledge://clouds/aliyun/products/searchengine/migrate-instance-config.md)。
- 返回为空、单项或多项时的放行与停止条件，以及不得臆断的过滤组合、排序与空结果语义，见「实例列表基数与目标身份核对」页；跨栈接入前还须按[复用适用性判断](knowledge://clouds/aliyun/products/searchengine/reuse-instance-check.md)核对适用性。
