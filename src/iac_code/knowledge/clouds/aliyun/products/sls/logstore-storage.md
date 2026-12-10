# 日志库的存储与写入配置

返回主入口：[日志服务 SLS](knowledge://clouds/aliyun/products/sls/sls.md)。本页覆盖 `ALIYUN::SLS::Logstore` 的存储、类型与写入相关决策；字段完整定义见[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-sls-logstore)。

## 何时创建日志库

需要为某类日志确定落地位置、保存时长、写入吞吐与采集方式时，在项目下用 `ALIYUN::SLS::Logstore` 创建日志库。一个项目下可创建多个日志库，如何划分属场景级决策。部署日志库本身不表示已有日志流入，写入采集（采集规则、WebTracking、SDK 写入等）需另行配置。

## 依赖与引用

- 必填 `Properties.ProjectName`、`Properties.LogstoreName`。项目属性名是 `ProjectName`，不是 `Project`。
- 已有项目：项目名经参数用 `Ref` 绑定；同栈新建项目：用 `Fn::GetAtt` 取 Project 的 `Name`，绑定写法见[日志项目的创建、复用与查询](knowledge://clouds/aliyun/products/sls/project-management.md)。
- 返回属性：`LogstoreName`、`ProjectName`，可作 `Fn::GetAtt` 目标；同栈索引的 `LogstoreName` 与模板输出应绑定这些真实返回值。

## 日志库类型：standard 还是 query

`Properties.Mode` 决定日志库类型：`standard`（标准型）支持查询与分析，`query`（查询型）面向查询。需要 SQL 统计分析或基于查询分析的告警时选 `standard`；仅检索场景可评估 `query`，两种模式的完整能力与计费差异以官方 schema 与产品文档为准。用户以文字指定类型时按映射显式写入：“标准型”对应 `Mode=standard`，“查询型”对应 `Mode=query`，即使与服务默认一致也不省略。

## 保留策略：有限天数还是永久保存

- `Properties.TTL`：数据保留天数，整数 1–3600，按合规与成本要求确定。保留天数属性是 `TTL`，不是 `Retention`，不得凭 API/SDK 参数习惯替换。
- `Properties.PreserveStorage`：`true` 启用永久保存，此时 `TTL` 不生效；要求有限保留时应为 `false` 并设置 `TTL`。
- 永久保留用 `PreserveStorage=true` 表达，而不是把 `TTL` 调大；启用永久保存后仍以为 `TTL` 生效是常见误解。单次场景的保留天数不构成产品默认建议。

## 分区与写入吞吐

- `Properties.ShardCount`：初始分区数，按预期写入吞吐评估。
- `Properties.AutoSplit`：是否自动分裂分区；启用（`true`）时必须设置 `Properties.MaxSplitShard`（自动分裂上限），漏配是常见遗漏；明确关闭时传 `false`。
- `MaxSplitShard` 应适配实际写入量与分区策略，精确取值范围以官方 schema 为准。

## 端上直采 WebTracking

`Properties.EnableTracking` 是 WebTracking 数据采集开关：需要浏览器/移动端等端上直采时启用，需要关闭 WebTracking 写入时置为 `false`。

## 易错边界

- 把日志库部署完成当作日志已流入；数据流入还依赖采集规则、WebTracking 或 SDK 写入等另行配置。
- 除 `ProjectName`、`LogstoreName` 外，其余属性的必填性以目标官方 schema 为准。本页未列出的属性（如分层存储、加密等）与未给出的取值范围，启用前查询[官方 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-sls-logstore)，不得凭字段名或 API/SDK 参数推断 ROS 属性名与层级。

## 来源

- `ALIYUN::SLS::Logstore`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-sls-logstore
- 官方模板仓库 SLS 示例（仅作结构参考，不整段复制）：https://github.com/aliyun/ros-templates/blob/master/resources/sls/sls.yml
