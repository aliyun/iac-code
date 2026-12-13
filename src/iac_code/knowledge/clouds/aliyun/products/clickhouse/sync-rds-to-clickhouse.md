# 将 RDS 数据同步到 ClickHouse

适用资源：`ALIYUN::ClickHouse::SynDb`（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-clickhouse-syndb)）。

## 何时采用与依赖

- 需要把已有 RDS 实例中的指定表同步到已有 ClickHouse 集群做分析时使用。前提：两侧实例均已存在、数据库账号可用；本资源只配置同步，不创建集群或 RDS 实例。
- `Properties.DbClusterId` 指向已有 ClickHouse 集群，`Properties.RdsId` 指向已有 RDS 实例。复用已有实例时经参数 `Ref` 传入 ID；实例在同一模板中创建时直接 `Ref` 创建资源。
- 集群 ID 来源二选一：调用方直接提供 ID（`Ref` 参数），或先经 `DATASOURCE::ClickHouse::DBCluster` 查询、用 `Fn::GetAtt` 取其 `DBClusterId` 输出传给 `DbClusterId`，形成先查集群、再配置同步的隐式依赖。选型判断见主入口，查询侧用法见[查询已有 ClickHouse 集群](knowledge://clouds/aliyun/products/clickhouse/query-existing-cluster.md)。

最短局部片段（占位符须逐字替换为任务指定的逻辑 ID 与参数名；SynDb 其余必填属性补齐后模板才能通过校验，本片段不是完整模板）：

```json
{
  "Resources": {
    "<数据源逻辑ID>": {
      "Type": "DATASOURCE::ClickHouse::DBCluster",
      "Properties": { "DBClusterId": { "Ref": "<集群ID参数名>" } }
    },
    "<同步任务逻辑ID>": {
      "Type": "ALIYUN::ClickHouse::SynDb",
      "Properties": {
        "DbClusterId": { "Fn::GetAtt": ["<数据源逻辑ID>", "DBClusterId"] },
        "RdsId": { "Ref": "<RDS实例ID参数名>" }
      }
    }
  }
}
```

## 必填配置（8 项）

按用途分组，类型与完整定义见[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-clickhouse-syndb)；其他部署模式的条件必选项按官方资源定义核对，不据本页推断：

- 目标与来源：`DbClusterId`（string，目标 ClickHouse 集群 ID，官方拼写为小写 b 的 `DbClusterId`）、`RdsId`（string，源 RDS 实例 ID）。
- 两侧数据库账号：`CkUserName` / `CkPassword`（ClickHouse 数据库账号与密码）、`RdsUserName` / `RdsPassword`（RDS 数据库账号与密码），均为 string；口令属敏感值，经 `NoEcho: true` 的 String 参数传入，避免明文回显。账号所需权限离线摘要未说明，按官方产品文档核对，不凭猜测放宽。
- 同步行为：`SkipUnsupported`（boolean，是否跳过不支持的表；必填，须显式布尔值，不得写成字符串或省略）、`SynDbTables`（list，待同步的表列表，约束 `Length.Max = 10`，最多 10 项）。`SynDbTables` 是 `Properties` 下的直接列表（完整路径 `Properties.SynDbTables`），可经 `Json` 参数 `Ref` 整体传入；列表项内部结构未在离线摘要展开，填写前必须查官方 schema 确认项结构，不得凭字段名或 API/SDK 参数推断 ROS 层级。

## 可选能力（按需启用）

- 连接端口：`ClickhousePort`（integer，官方拼写小写 h）、`RdsPort`（integer），用户明确指定连接端口时填写。
- 同步限速：`LimitUpper`（integer，每秒同步的最大行数），需要控制对源库或目标集群的压力时填写。
- RDS 网络定位：`RdsVpcId`（string，RDS 实例所属 VPC ID）、`RdsVpcUrl`（string，RDS 内网地址），需要显式指定时填写。
- 离线摘要未给出可选属性的默认值、取值范围与条件必填关系；不主动补齐，启用前查[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-clickhouse-syndb)。

## 输出属性（Fn::GetAtt）

`DbClusterId`、`RdsId`、`SynDbs`，大小写逐字一致；`SynDbs` 的结构未在摘要展开，作为输出使用前按官方 schema 核对。

## 易错边界

- 集群 ID 拼写对照：SynDb 的属性与输出为 `DbClusterId`（小写 b），数据源的属性与输出为 `DBClusterId`（大写 B）；两者指同一集群 ID，拼写不可互换。
- `ClickhousePort` 的官方拼写是 `Clickhouse`（小写 h），不是 `ClickHousePort`。
- `SkipUnsupported` 不是可省略的开关；`SynDbTables` 不是逗号分隔字符串或无上限列表，超过 10 项须拆分为多个同步任务或调整同步范围。缺必填项或类型不符会导致模板校验失败。
- 布尔与列表属性经参数传入时，参数 `Type` 须与属性类型匹配（boolean 对应 `Boolean`，list 对应 `Json`），类型不匹配会在模板校验阶段暴露。
- `Fn::GetAtt` 属性名必须逐字取自该资源的官方输出清单；不得把凭记忆或 API/SDK 返回字段想象出的名称、错误大小写当作 ROS 输出。
- 模板通过 JSON 解析或校验不代表同步链路、账号权限或运行时健康已验证；同步失败排查时先核对两侧账号与网络配置。
