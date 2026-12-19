# 创建 AnalyticDB 湖仓版资源组

本页是 [AnalyticDB MySQL 版产品入口](knowledge://clouds/aliyun/products/adb/adb.md) 的资源组创建专题，适用于 `ALIYUN::ADBLake::ResourceGroup`。数据库账号创建与 `RamUser` 关联判定见[为 AnalyticDB 集群创建数据库账号](knowledge://clouds/aliyun/products/adb/adb-account.md)；把已有账号绑定到资源组见[将 AnalyticDB 湖仓版账号绑定到资源组](knowledge://clouds/aliyun/products/adb/adb-resource-group-account-binding.md)。

本页的必填、枚举、更新、输出与命名结论依据[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-adblake-resourcegroup)；资源组用途、默认资源组限制、任务类型与执行方式依据[资源组说明](https://help.aliyun.com/zh/analyticdb/analyticdb-for-mysql/user-guide/resource-group-and-load-management/)与[新建和管理资源组](https://help.aliyun.com/zh/analyticdb/analyticdb-for-mysql/user-guide/create-and-manage-resource-groups)。未覆盖的格式细节、取值区间与云端配额以对应官方链接为准。

## 何时采用与依赖什么

- 已有湖仓版（3.0）集群，需要在集群内创建自定义资源组做交互与批处理负载隔离，或为 `ALIYUN::ADBLake::ResourceGroupAccountBinding` 准备目标资源组时使用本类型；它不创建集群、数据库账号或绑定关系。无隔离或绑定需求时不为「规范」额外创建资源组。
- 产品指南说明：每个集群默认有 `user_default`（Interactive）资源组，内核 3.2.2.8 及以上的新购集群另有 `serverless`（Job）资源组；未新建其他资源组时 XIHE 查询由 `user_default` 执行、Spark 作业由 `serverless` 执行（[新建和管理资源组](https://help.aliyun.com/zh/analyticdb/analyticdb-for-mysql/user-guide/create-and-manage-resource-groups)）。
- 集群自带默认资源组（如 `user_default`、`serverless`）不适合作为账号绑定目标：产品文档说明默认资源组不支持绑定数据库账号；需要绑定账号时创建或选择自定义资源组（[资源组说明](https://help.aliyun.com/zh/analyticdb/analyticdb-for-mysql/user-guide/resource-group-and-load-management/)）。
- `DBClusterId`、`Engine`、`GroupName`、`GroupType` 均必填且为 String（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-adblake-resourcegroup)）。`DBClusterId` 是目标湖仓版（3.0）集群 ID；复用已有集群时由调用方传入并核对集群存在、形态与就绪状态，同栈创建集群时引用集群资源可返回集群 ID 的 `Ref` 或 `Fn::GetAtt`，让 ROS 形成隐式依赖，不虚构集群输出。
- 复用已有资源组时，绑定资源只消费其名称；同栈管理资源组时，先创建本资源，再由绑定资源引用本资源可返回的 `GroupName`。账号、集群与资源组的 `DBClusterId` 必须指向同一目标集群，否则模板语法正确也可能在部署期失败。

## Interactive 还是 Job

- `GroupType` 取值为 `Interactive` 与 `Job`，大小写完全一致，不用同义改写、缩写或另一资源的枚举替代（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-adblake-resourcegroup)）。`Interactive` 面向高 QPS、低 RT 的在线/交互分析；`Job` 面向高吞吐离线跑批；分开建组可避免长批处理影响在线查询（[新建和管理资源组](https://help.aliyun.com/zh/analyticdb/analyticdb-for-mysql/user-guide/create-and-manage-resource-groups)）。
- 两种任务类型的执行方式不同：`Interactive` 使用常驻计算资源、以 MPP 方式执行查询，响应通常毫秒级；`Job` 拉起临时计算资源、以 BSP 方式执行，响应通常秒级或分钟级，临时资源量在 0 ACU 与该组最大资源之间（[新建和管理资源组](https://help.aliyun.com/zh/analyticdb/analyticdb-for-mysql/user-guide/create-and-manage-resource-groups)）。
- `GroupType` 不可原地更新，产品文档也说明自定义资源组不支持修改任务类型；选错按替换重建评估，先确认对绑定关系与业务连接的影响。
- 计算资源量按类型规划：`MinComputeResource`、`MaxComputeResource` 可选且可更新。官方示例给出常见起点为 `Interactive` 16 ACU、`Job` 0 ACU，完整区间、步长与云端上限以官方定义为准，不当作校验白名单（[官方资源文档示例](https://help.aliyun.com/zh/ros/developer-reference/aliyun-adblake-resourcegroup)）。
- `EnableSpot`、`ClusterMode`、`AutoStopInterval`、`EngineParams`、`Rules` 等可选属性会影响运行方式与成本；仅调用方明确要求时填写，并按对应官方字段定义核对取值。`Rules` 仅在需要作业投递规则时填写，单条对象含 `GroupName`、`QueryTime`、`TargetGroupName`；产品指南说明作业投递规则受引擎支持情况限制，不确定时先核对目标集群。

## 与账号和绑定的关系

- 三个类型分工：本类型创建资源组，`ALIYUN::ADBLake::Account` 创建数据库账号，`ALIYUN::ADBLake::ResourceGroupAccountBinding` 把已有账号绑定到同集群已有资源组；不互相替代，也不把创建职责转移给绑定资源。
- `Engine` 枚举不互推：本资源取值为 `AnalyticDB`（官方标为默认值，ROS 模板仍显式传入）与 `SparkWarehouse`；账号资源取值为 `AnalyticDB` 与 `Clickhouse`。不要把账号的引擎枚举套到资源组，反之亦然。
- `Engine` 按目标集群使用的引擎选择，并与 `GroupType` 一起在创建前定案。官方未给出完整「引擎 + 任务类型」组合矩阵，组合报错时先核对集群形态与可用资源组类型，不凭产品名推断。
- 本资源输出 `GroupUsers` 表示资源组绑定的 RAM 用户；账号资源的 `RamUser` 表示把数据库账号关联到 RAM 用户的账号 ID，是另一类关系，两者不混用（账号侧判定见[账号专题](knowledge://clouds/aliyun/products/adb/adb-account.md)）。

## 输出与更新边界

- `Fn::GetAtt` 可取 `GroupName`、`GroupType`、`GroupUsers`（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-adblake-resourcegroup)）。下游需要集群 ID 时回到集群来源，需要账号名时回到账号资源或输入参数，不向本资源索取；`GroupUsers` 不能替代数据库账号名或绑定资源输出。
- `DBClusterId`、`Engine`、`GroupName`、`GroupType` 不可原地更新；修改这些字段按替换重建评估。官方属性表将多数可选字段标为可更新，但官方将 `MinClusterCount`、`MaxClusterCount`、`ClusterSizeResource` 标为预留参数，仅调用方明确要求时填写。
- `GroupName` 约束：长度 1–255 个字符，以字母或数字开头，可包含大小写字母、数字、下划线与连字符；schema 模式为 `^[a-zA-Z0-9][a-zA-Z0-9_-]{0,254}$`（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-adblake-resourcegroup)）。与绑定资源的 `GroupName` 规则一致；不把数据库账号名的小写规则套到资源组名。

## 常见故障与配置排查

- 类型选错：本资源只创建资源组；创建账号用 Account 类型，账号与资源组的关联用 ResourceGroupAccountBinding 类型，不互相替代。
- `Engine` 取值报错：先确认本资源枚举是 `AnalyticDB` 与 `SparkWarehouse`，没有误用账号资源的 `Clickhouse`，回查「与账号和绑定的关系」。
- 必填或枚举报错：逐项核对 `DBClusterId`、`Engine`、`GroupName`、`GroupType` 的来源、类型与官方大小写；确认没有把账号输入、绑定输入或启用开关误作本资源属性值。
- 部署期找不到集群或组合不匹配：核对 `DBClusterId` 指向湖仓版（3.0）集群且已就绪，目标集群是否支持所选 `Engine` 与 `GroupType`；同栈依赖用集群可返回集群 ID 的输出表达，不虚构输出。参数校验通过不代表云端权限、库存或部署结果已通过。
- 账号绑定失败：确认目标资源组是同集群内可绑定数据库账号的自定义资源组，且账号与资源组同属一个集群；默认资源组不支持绑定数据库账号，回查「何时采用与依赖什么」与[绑定专题](knowledge://clouds/aliyun/products/adb/adb-resource-group-account-binding.md)。
- 变更被拒：比对新旧模板定位真正变化的字段；必填四项与 `GroupType` 均不可原地更新，按替换重建分流，可选字段更新仍需遵守官方取值和单位，回查「Interactive 还是 Job」与「输出与更新边界」。
- 输出属性不存在：只取 `GroupName`、`GroupType`、`GroupUsers`，其余值回对应来源，回查「输出与更新边界」。

通用条件写法与查询回退边界见[关联 AnalyticDB 集群并核对账号配置](knowledge://clouds/aliyun/products/adb/adb-cluster-binding.md)。
