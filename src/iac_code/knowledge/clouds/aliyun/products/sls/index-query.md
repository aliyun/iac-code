# 索引与查询分析配置

返回主入口：[日志服务 SLS](knowledge://clouds/aliyun/products/sls/sls.md)。本页覆盖 `ALIYUN::SLS::Index` 的结构与查询能力决策；字段完整定义见[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-sls-index)。

## 何时建索引

需要对日志做搜索或 SQL 分析时，为目标日志库配置 `ALIYUN::SLS::Index`。索引配置决定哪些内容可查询、哪些字段可分析；完成采集并写入数据后查询才有结果，只部署 Logstore 不建索引时无法检索。基于查询/分析的告警还依赖索引生效与日志库的查询分析能力（类型选择见[日志库的存储与写入配置](knowledge://clouds/aliyun/products/sls/logstore-storage.md)）。是否建索引、建哪些字段索引由查询需求决定，不默认补齐。

## 目标定位与依赖

必填 `Properties.ProjectName` 与 `Properties.LogstoreName`，共同定位同一项目下的一个日志库，`ProjectName` 须与目标日志库所属项目一致。同栈新建日志库时，`LogstoreName` 用 `Fn::GetAtt` 读取日志库资源的 `LogstoreName` 返回属性，同时形成隐式依赖；复用已有日志库时两个名称经参数用 `Ref` 绑定。最短局部片段（占位符，仅示意配置对象与列表项两种嵌套，非完整模板）：

```json
{
  "ProjectName": { "Ref": "<ProjectNameParam>" },
  "LogstoreName": { "Fn::GetAtt": ["<LogstoreLogicalId>", "LogstoreName"] },
  "FullTextIndex": { "Enable": true },
  "KeyIndices": [ { "Name": "<字段名>", "Type": "text" } ]
}
```

## 全文索引还是字段索引

依据[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-sls-index)：

- **全文索引**：`Properties.FullTextIndex` 是配置对象，子字段 `Enable`（是否启用）、`CaseSensitive`（是否大小写敏感）、`IncludeChinese`（是否支持中文）均属该对象，不是资源顶层属性。中文日志需要中文分词支持时启用 `IncludeChinese`；中文支持开关的 ROS 属性名是 `IncludeChinese`，既有模板出现其他写法（如 `Chinese`）时，先核对目标官方 schema 再决定沿用或修正。
- **字段索引**：`Properties.KeyIndices` 是列表，列表项字段 `Name`（字段名）、`Type`（字段类型）、`EnableAnalytics`（是否对该字段启用统计分析）属于列表项，不要平铺到资源顶层，也不是 Logstore 的属性。`Type` 的常见示例有 `text`、`long`、`double`，分别服务于文本检索与数值查询；这是常见示例而非完整枚举，完整取值见官方定义。
- **条件约束**：全文索引与字段索引至少启用一种；仅需全文索引时设置 `FullTextIndex.Enable=true`，可不设置 `KeyIndices`。
- **字段索引不等于统计分析**：是否启用 `EnableAnalytics` 由查询分析需求决定，不应默认补齐。
- 未覆盖的子字段（如分词符）与完整取值以官方 schema 为准，使用前查询确认。

## 返回与输出

官方资源文档未公布 Index 的返回属性；不要对 Index 使用或虚构 `Fn::GetAtt` 属性。需要输出项目名或日志库名时，绑定 Project 的 `Name` 或 Logstore 的 `ProjectName`、`LogstoreName`。

## 变更与重复创建

- 一个日志库至多对应一个索引；目标日志库已有索引时，应管理对应的现有栈资源，重复创建会冲突。更新已有栈时保留现有索引与采集配置。
