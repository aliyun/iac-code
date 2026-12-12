# 同步任务字段核对：ALIYUN::ClickHouse::SynDb

回[云数据库ClickHouse 入口](knowledge://clouds/aliyun/products/clickhouse/clickhouse.md)。本页只讲填写同步任务时会改变配置或排查结论的字段判断；必填清单与版本选型结论在入口页，存量栈改配置见[同步任务配置变更与既有实例保护](knowledge://clouds/aliyun/products/clickhouse/syndb-change-and-protection.md)。

## 何时采用与依赖

目标是把已有 RDS MySQL 实例的指定表同步到已有 ClickHouse 社区兼容版集群。两侧实例必须先存在：同栈创建时用 `Ref` / `Fn::GetAtt` 传实例 ID，跨栈或外部复用时用参数传入。本资源只声明同步任务；两侧数据库账号、网络连通与访问白名单需由用户在数据库侧具备，官方摘录未说明该资源会创建账号或放通网络，排查同步失败时先核对这些前置条件。

## 账号口令与参数类型

- 两侧账号口令经参数传入，口令使用 `NoEcho: true` 的 String 参数，避免明文回显；`SynDbTables` 用 `Json` 参数整体 `Ref`；`SkipUnsupported` 用 `Boolean` 参数或显式布尔字面量，不要写成字符串 `"true"`。
- 属性类型与参数类型对应：string 对应 `String`、integer 对应 `Number`、boolean 对应 `Boolean`、list 对应 `Json`。

## 同步范围：SynDbTables

- `Properties.SynDbTables` 是 `Properties` 下的直接列表，约束 `Length.Max = 10`，即最多 10 项。
- 官方 `SynDbTables` 属性含 `Schema`（String，必填，数据库名）与 `Tables`（List，必填，表信息），两者同样标注不允许更新。
- `Tables` 列表项内部字段在离线摘录中未展开，填写前查官方 `SynDbTables` 属性说明或 `GetResourceType`，不得凭字段名或 API/SDK 参数推断 ROS 层级。
- 同步范围超过列表上限时，不能靠加长列表解决，需按官方约束重新划分同步范围（例如拆成多个同步任务资源），并确认业务上可接受；拆分出的每个任务仍受同一套必填与不可更新约束。

## 连接与限流（可选，按需启用）

- `ClickhousePort` / `RdsPort`：用户明确指定连接端口时填写，官方拼写为 `ClickhousePort`（小写 h）。
- `RdsVpcId` / `RdsVpcUrl`：需要指定 RDS 所属 VPC 与内网地址时填写；连通性排查优先核对这两项与实例实际网络是否一致。
- `LimitUpper`：每秒最多同步的行数，用于限制同步对源库与目标集群的压力。
- 离线摘录未给出这些属性的默认值、取值范围与条件必填关系，不主动补齐默认值；启用前查官方 schema。

## 输出与引用

- `Fn::GetAtt` 可用属性只有 `SynDbs`（同步数据）、`DbClusterId`、`RdsId`，大小写逐字一致；`SynDbs` 结构未在摘录展开，作为输出使用前核对官方定义。
- 与数据源组合时，`DbClusterId` 取数据源的 `DBClusterId` 输出，形成对数据源的隐式依赖（先查集群、再配置同步）；数据源输出清单见[已有集群信息查询](knowledge://clouds/aliyun/products/clickhouse/dbcluster-datasource.md)。若用户直接给出集群 ID，`DbClusterId` 直接 `Ref` 对应参数即可，数据源不是必需步骤。

最短局部片段（占位符须逐字替换为用户指定的逻辑 ID 与参数名；其余必填属性补齐后才是可校验模板，此处不是完整模板）：

```json
{
  "Type": "ALIYUN::ClickHouse::SynDb",
  "Properties": {
    "DbClusterId": { "Fn::GetAtt": ["<数据源逻辑ID>", "DBClusterId"] },
    "RdsId": { "Ref": "<RDS实例ID参数名>" },
    "SkipUnsupported": { "Ref": "<布尔参数名>" },
    "SynDbTables": { "Ref": "<Json参数名>" }
  }
}
```

## 离线校验点

- 8 项必填齐全；`SkipUnsupported` 为显式布尔；`SynDbTables` 为列表且不超过 10 项，项内按官方结构含 `Schema` 与 `Tables`。
- `Fn::GetAtt` 属性名在上述三项输出内；`DbClusterId` 未误写为 `DBClusterId`。
- 口令参数为 `NoEcho: true`；未擅自添加可选默认值。
- 以上只覆盖模板层面；未执行 `ValidateTemplate` 或部署时如实说明，不代表库存、权限、部署或运行时健康已验证。

## 官方资料

- `ALIYUN::ClickHouse::SynDb` 属性、`SynDbTables` 结构与返回值：https://help.aliyun.com/zh/ros/developer-reference/aliyun-clickhouse-syndb
- `DATASOURCE::ClickHouse::DBCluster`：https://help.aliyun.com/zh/ros/developer-reference/datasource-clickhouse-dbcluster
