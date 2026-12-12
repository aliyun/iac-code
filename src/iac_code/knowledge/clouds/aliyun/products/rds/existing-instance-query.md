# 引用既有 RDS 实例并输出属性

返回：[阿里云 RDS 产品指南](knowledge://clouds/aliyun/products/rds/rds.md)。

`DATASOURCE::RDS::DBInstance` 用于查询 RDS 实例，并把查询结果暴露给 `Fn::GetAtt`。它适合“实例已经存在，模板只读取其配置、网络或状态”的场景；该数据源不创建、修改或释放实例，也不创建 VPC、交换机等配套资源。 [DATASOURCE::RDS::DBInstance](https://help.aliyun.com/zh/ros/developer-reference/datasource-rds-dbinstance)

## 何时采用

- **复用既有实例**：实例由其他流程或团队创建和维护，本模板只引用实例 ID、引擎版本、规格、存储、网络、状态或保护配置，用于输出或后续资源配置。
- **不承担实例生命周期**：需要新建、变更或释放实例时，不要用查询数据源代替对应资源或操作；本类型只读。
- **更新时需要最新属性**：如果资源栈更新时应重新读取实例当前属性，选择 `Always`；否则使用默认 `Never`，避免每次更新都刷新数据源。

如果只需要评估可创建规格，请先看 [可用性查询](knowledge://clouds/aliyun/products/rds/availability.md)。

## 输入与刷新决策

| 决策 | 建议 | 边界 |
|------|------|------|
| `DBInstanceId` | 要引用一个确定实例时，显式传入目标实例 ID。 | 官方定义为 `String`、可选、允许更新；省略时如何选择实例不在本页推断，需按官方资源定义和实际查询结果核对。 |
| `RefreshOptions` | 只需要首次查询结果时用默认 `Never`；资源栈更新时必须重读实例属性时用 `Always`。 | 有效值仅为 `Never`（默认，更新资源栈时不刷新数据源）和 `Always`（更新资源栈时始终刷新数据源）。 |

`DBInstanceId` 与 `RefreshOptions` 均允许更新：改变 `DBInstanceId` 会改变查询目标，改变 `RefreshOptions` 会改变资源栈更新时是否刷新数据源。完整属性与返回值以官方资源文档为准，不要把本页常用字段当作校验白名单。

## 选择输出字段

以下为常用输出，按下游实际需要暴露，不要为了“全量审计”把所有字段都写成模板输出：

| 输出 | 用途 | 注意 |
|------|------|------|
| `DBInstanceId` | 标识查询到的实例，或传给后续 RDS 资源作为实例输入。 | 这是实例 ID，不是资源逻辑 ID。 |
| `Engine`、`EngineVersion` | 核对引擎与版本兼容性，辅助后续配置选择。 | 引擎和版本取值以实例及官方文档为准。 |
| `DBInstanceClass`、`DBInstanceStorage` | 输出实例规格和存储空间，用于容量核对或配置登记。 | `DBInstanceStorage` 单位为 GB。 |
| `DBInstanceStorageType` | 如需核对存储类型，可与规格和容量一起输出。 | 取值以官方返回和实例实际配置为准。 |
| `Port` | 输出内网连接端口，用于连接串或网络配置核对。 | 只读取端口，不通过数据源修改端口。 |
| `InstanceNetworkType`、`VSwitchId` | 核对网络类型和交换机，判断连接路径。 | 网络取值与可连通性需结合实际 VPC/交换机配置判断。 |
| `DBInstanceStatus` | 判断实例当前状态是否满足后续操作条件。 | 状态枚举不在本页推断，以官方返回为准。 |
| `PayType` | 输出付费方式，用于成本或续费决策。 | 不要据该输出推断未列出的计费规则。 |
| `DeletionProtection` | 输出是否已开启释放保护。 | 该字段是查询结果，不是开关配置。 |
| `DBInstanceType` | 补充核对实例类型或角色。 | 与 `IncrementSourceDBInstanceId` 结合判断；具体取值和含义以官方返回为准。 |
| `IncrementSourceDBInstanceId` | 判断实例角色：未返回表示主实例。 | 有值说明存在增量数据来源实例；官方示例说明灾备实例和只读实例的增量数据来源是主实例，但仅凭该 ID 不能区分只读或灾备，需结合 `DBInstanceType` 等返回属性核对。 |

完整输出列表见 [DATASOURCE::RDS::DBInstance](https://help.aliyun.com/zh/ros/developer-reference/datasource-rds-dbinstance)。

## 最小局部片段

以下片段仅展示资源与输出的对应关系，不是完整模板；参数名、逻辑 ID 和输出名按实际模板调整：

```json
{
  "Resources": {
    "ExistingDB": {
      "Type": "DATASOURCE::RDS::DBInstance",
      "Properties": {
        "DBInstanceId": {"Ref": "ExistingDBInstanceId"},
        "RefreshOptions": "Never"
      }
    }
  },
  "Outputs": {
    "ExistingDBInstanceId": {
      "Value": {"Fn::GetAtt": ["ExistingDB", "DBInstanceId"]}
    },
    "ExistingEngine": {
      "Value": {"Fn::GetAtt": ["ExistingDB", "Engine"]}
    }
  }
}
```

静态核对时确认：`Type` 使用完整类型名 `DATASOURCE::RDS::DBInstance`；`DBInstanceId` 引用的是目标实例 ID；`RefreshOptions` 只写 `Never` 或 `Always`；每个 `Fn::GetAtt` 的资源名和属性名同时匹配模板中的资源逻辑 ID 和官方返回属性。

## 排查与易错边界

- 查询结果不符合预期时，先确认 `DBInstanceId` 是否指向目标实例，再检查刷新策略。
- 栈更新后属性未变化时，检查 `RefreshOptions` 是否为 `Never`；需要每次更新都重新查询时改为 `Always`。
- 把数据源当作实例资源使用：该类型不会创建、修改或释放 RDS 实例。
- 把 `DBInstanceId` 可选误解为“可以不指定目标”：要引用确定实例时应显式传 ID；省略时的解析结果需另行核对。
- 把 `RefreshOptions: Never` 误解为冻结实例：它只描述资源栈更新时是否刷新数据源，不阻止实例在云上变化。
- 把 `IncrementSourceDBInstanceId` 有值直接判定为只读或灾备：官方说明只保证未返回时为主实例；有值时应结合其他实例信息判断角色。
- 输出全部字段：应只选择下游确实需要的属性，避免暴露不必要的实例详情。
