# 创建参数模板与配置排查（ALIYUN::POLARDB::ParameterGroup）

返回 [PolarDB 主入口](knowledge://clouds/aliyun/products/polardb/polardb.md)。本页覆盖为 MySQL 集群统一下发自定义参数前新建参数模板的决策、创建前核对与常见故障排查，依据[官方资源页](https://help.aliyun.com/zh/ros/developer-reference/aliyun-polardb-parametergroup)；已有模板的只读发现与详情核对分别见[查询参数模板列表](knowledge://clouds/aliyun/products/polardb/query-parameter-groups.md)与[查询参数模板详情](knowledge://clouds/aliyun/products/polardb/query-parameter-group.md)。

## 何时采用

- 需要为多个 MySQL 集群统一下发自定义参数，且没有可复用模板时，声明 `ALIYUN::POLARDB::ParameterGroup` 创建模板。先查已有模板，避免重复建相近模板；模板 ID 未知用列表数据源，已知 ID 用详情数据源。
- 本资源创建参数模板，不创建集群；官方属性表也没有把模板绑定到某个集群的 `DBClusterId` 输入。创建成功不等于模板已应用到任何集群，实际应用路径以 PolarDB 产品文档为准，本页不推断写法。
- 目标集群是 PostgreSQL 或 Oracle 时不走本路径：官方资源页把 `DbType` 的当前支持范围写为仅 MySQL。为其他引擎调参时先查对应引擎的产品文档，不要把集群引擎硬填成 MySQL 来“绕过”校验。
- 集群引擎与版本来自同栈 `DBCluster` 的 `DBType`/`DBVersion` 输入，或既有集群查询结果；本资源与集群没有属性引用关系，版本匹配需要人工核对，见[集群创建与复用](knowledge://clouds/aliyun/products/polardb/cluster-create-or-reuse.md)与[查询已有集群](knowledge://clouds/aliyun/products/polardb/query-existing-clusters.md)。

## 创建前检查点

1. **引擎与版本**：`DbType`、`DbVersion` 均必填。`DbType` 当前仅支持 `MySQL`；`DbVersion` 官方取值为 `5.6`、`5.7`、`8.0`。模板版本必须与目标 MySQL 集群版本一致；版本不同不要计划复用同一模板（[资源页](https://help.aliyun.com/zh/ros/developer-reference/aliyun-polardb-parametergroup)）。
2. **参数合法范围**：`Parameters` 必填，是参数详情列表；每个条目的 `ParamName`、`ParamValue` 均为必填 String。写入前先经官方资源页提示的 `DescribeParameterTemplates` 查看目标数据库引擎版本的参数详情，包括参数名称与取值范围，再核对模板里的名称和值，不要凭旧集群配置或字段名推断可写值。
3. **名称规则**：`ParameterGroupName` 必填。官方要求由英文、数字和下划线（`_`）组成，以字母开头，不能包含中文，不能以下划线结尾，长度为 8～64 个字符（可先用 `mysql_cfg_v1` 这类形态自检）。描述类说明不要塞进名称；如需描述，使用 `ParameterGroupDesc`（官方约束为 0～199 个字符），资源组归属用可选 `ResourceGroupId`。
4. **变更预期**：官方属性表把本资源列出的属性均标为不可更新，包括必填项与可选项。不要假设可以在栈更新中原地改参数名、参数值、引擎、版本或名称；修改或替换路径先核对官方资源页与产品文档，本页不臆造未核实的操作。

`ParamValue` 按资源页定义为 String。即使参数在数据库语义上是数字，也先按 ROS 属性要求核对传递类型，不要因字段名而改写成 Number。
资源属性 `Parameters` 是参数详情列表，不要与 ROS 模板顶层的 `Parameters` 参数定义混淆；条目内字段写作 `ParamName`、`ParamValue`。

## 输出与应用前检查

- `ParameterGroupId` 是模板 ID，可作为后续只读详情查询或运维流程的定位标识；不要臆造 ID，也不把调用方参数名当作返回 ID。
- `ForceRestart` 表示应用该参数模板是否需要重启集群。创建后、真正应用前先读取该返回值（或经单模板详情数据源核对），需要重启时安排业务低峰窗口、评估连接中断影响并准备回滚预案，不要当作无损变更。
- `Parameters`、`ParameterCounts` 等返回属性可用于审计模板内容与改动规模；完整返回属性列表见[资源页](https://help.aliyun.com/zh/ros/developer-reference/aliyun-polardb-parametergroup)。

## 常见故障排查

- **名称类创建失败**：先逐项检查 `ParameterGroupName`——是否以英文字母开头、是否只含英文/数字/下划线、是否包含中文、是否以下划线结尾、长度是否在 8～64 个字符内。修正名称后重试；这类是确定性约束错误，不应靠反复提交原值碰运气。
- **引擎不匹配**：目标集群不是 MySQL，或 `DbVersion` 不是 `5.6`/`5.7`/`8.0` 时，本资源不是可用路径。先核对集群引擎与版本，再选择对应引擎的官方调参方式；不要把模板的 `DbType` 写成 MySQL 后再计划应用到其他引擎集群。
- **参数名或取值被拒绝**：回到 `DescribeParameterTemplates`，按目标引擎版本核对参数名、取值范围和值的形式；同时检查 ROS 侧 `ParamName`/`ParamValue` 均已填写且值按 String 传递。文档或元数据查询临时失败时，只把未确认项标注出来，不用猜值替代官方范围。
- **认为可以原地更新**：官方页所有属性均标注不可更新。若后续需要变更模板内容或名称，先核对官方支持的修改/重建路径；不要把栈更新当成参数模板的原地编辑，也不要假设 `ParameterGroupId` 保持不变。
- **应用前未评估重启**：先核对 `ForceRestart`，再决定应用窗口。若返回需要重启而业务正在高峰，应推迟应用或先完成变更预案；只创建模板本身不会自动改集群参数。
- **拼写与大小写**：本资源使用 `DbType`、`DbVersion`（`Db` 的 b 小写），而 `ALIYUN::POLARDB::DBCluster` 使用 `DBType`/`DBVersion`（`DB` 全大写）。ROS 属性名区分大小写，混用属于“属性不存在”类确定性错误，应修正字段名而不是原样重试。
- **误以为会自动绑定集群**：本资源不接收 `DBClusterId`，也不会等待集群创建；需要应用到集群时另行核对[产品指南](https://help.aliyun.com/zh/polardb/)与官方资源页。

## 依赖与排序

- 创建模板不依赖同栈集群资源，可在集群创建前、后或并行声明；若业务流程要求模板仅在集群就绪后创建，用 `DependsOn` 显式排序，而不是臆造不存在的集群引用属性。
- 模板与目标集群的匹配是业务核对项，不是 ROS 自动推导的依赖。多集群共用同一模板时，逐个核对每个集群的引擎与版本。
- 下游引用 `ParameterGroupId` 等输出会形成对该模板资源的隐式依赖；`Fn::GetAtt` 只能指向已声明资源的合法返回属性。创建成功不等于参数已生效，应用方式与生效结果由部署方在云端核对。
- 需要复用既有模板时改走 `DATASOURCE::POLARDB::ParameterGroups` 与 `DATASOURCE::POLARDB::ParameterGroup`，不要重复创建；查询专题见[列表](knowledge://clouds/aliyun/products/polardb/query-parameter-groups.md)与[详情](knowledge://clouds/aliyun/products/polardb/query-parameter-group.md)。

完整语法、属性表、返回值与官方 YAML/JSON 示例见[ALIYUN::POLARDB::ParameterGroup 资源页](https://help.aliyun.com/zh/ros/developer-reference/aliyun-polardb-parametergroup)；本页只保留影响创建、配置与排查决策的规则，不复制完整部署模板。
