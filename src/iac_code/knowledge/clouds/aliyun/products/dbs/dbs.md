# DBS（数据灾备DDR）

DBS（数据灾备DDR）为数据库提供备份与恢复能力：备份计划持续保护源端实例，产生的备份集可用于恢复或导出。本页覆盖 ROS 原生模板中的两类操作：查询已有备份计划（[`DATASOURCE::DBS::BackupPlan`](https://help.aliyun.com/zh/ros/developer-reference/datasource-dbs-backupplan)，只读数据源），以及为已有备份集创建下载任务（[`ALIYUN::DBS::Download`](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dbs-download)，把备份数据导出为临时下载链接或转存到 OSS）。两者都不创建备份计划或备份集，前提是源实例与备份数据已在云端存在；新建备份计划或产生新备份集需另行使用其他 DBS 资源或控制台操作，本入口不覆盖。

## 核心选型

- 只需获取已有备份计划的详情（源端实例、备份策略、存储位置、跨账号配置等）供模板引用或栈输出 → [查询已有备份计划](knowledge://clouds/aliyun/products/dbs/query-backup-plan.md)。
- 需要把备份数据交付调用方（临时 URL）或存入指定 OSS Bucket → [下载备份集](knowledge://clouds/aliyun/products/dbs/download-backup-set.md)。下载目标（OSS/URL）、备份集类型（全量/时间点）与目标格式决定必填和条件必填字段。

## 资源依赖与关键约束

- 依赖链条固定：已有备份计划 → 源端实例 → 备份集 → 下载任务。`ALIYUN::DBS::Download` 的属性中没有 `BackupPlanId`，不能直接引用备份计划；备份集信息也不在数据源输出中，备份集 ID 由调用方提供或经 DBS `DescribeBackups` API 查询。
- 典型组合是先查询计划、再创建下载任务：在下载任务属性中用 `Fn::GetAtt` 引用数据源输出即建立隐式依赖，保证先查询后创建；只有顺序无法用引用表达时才另加 `DependsOn`。
- 下载目标为 OSS 时，Bucket、地域、目的路径三者缺一不可；目标为 URL 时链接有有效期限制。取值、范围与待核实条款见[下载备份集](knowledge://clouds/aliyun/products/dbs/download-backup-set.md)。
- 删栈清理风险：下载任务默认在删除栈时连带删除 OSS 中的备份集；需要保留备份数据时必须在建栈前显式关闭该行为，设置方法见下载专题。
- 官方摘要存在截断条款（各专题内已逐处标注）；涉及这些条款的配置使用前经 ROS `GetResourceType`（`ResourceType` 取对应资源类型）或上方链接的官方资源定义核实，不得凭记忆补全枚举、条件必填或字段结构。

## 通用语法与导航

- 条件（Conditions）、`Ref` / `Fn::GetAtt` 等 ROS 通用规则：[ROS 原生模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)。
- 产品知识与专题导航：[产品知识索引](knowledge://clouds/aliyun/products/index.md)。
