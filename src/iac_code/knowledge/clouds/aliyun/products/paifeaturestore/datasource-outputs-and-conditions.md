# 读取数据源返回值与按条件创建

返回 [PAI 特征平台主入口](knowledge://clouds/aliyun/products/paifeaturestore/paifeaturestore.md)。

## 何时采用

需要在栈输出中暴露数据源标识、名称或连接信息，或同一模板在不同环境下选择性创建数据源时，按本页处理返回值与条件；数据源在所有环境都必建且无需输出时，只需满足[接入数据源](knowledge://clouds/aliyun/products/paifeaturestore/datasource-onboarding.md)中的属性约束。

## 返回值边界（Fn::GetAtt）

官方可用返回属性：`Config`、`CreateTime`、`DatasourceId`、`DatasourceName`、`Type`、`Uri`、`WorkspaceId`（据[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-paifeaturestore-datasource)）。

- `DatasourceId`、`CreateTime` 仅在创建后生成，只能作输出，不能写入 `Properties`；获取创建后的数据源 ID 用 `DatasourceId`。
- `InstanceId` 只是输入属性，不在返回属性列表内，不能用 `Fn::GetAtt` 获取。
- `Config`、`DatasourceName`、`Type`、`Uri`、`WorkspaceId` 既是输入也是输出属性：输入来自参数或上游，输出经 `Fn::GetAtt` 读取创建后的值，二者不要混淆。
- `Fn::GetAtt` 的属性名必须来自上述列表，第一个元素必须是已声明资源的逻辑 ID；`Ref` 用于引用已声明资源、参数或支持的 ROS 伪参数，两者合法目标集合不同，不能混用。
- 输出 `Config` 可能回显连接配置，含凭据时按需选择输出字段，处理方式见[接入数据源](knowledge://clouds/aliyun/products/paifeaturestore/datasource-onboarding.md)。

获取创建后数据源 ID 的最短片段：`{"Fn::GetAtt": ["<资源逻辑ID>", "DatasourceId"]}`。

## 按环境条件创建

用 `Conditions` 控制 `ALIYUN::PaiFeatureStore::Datasource` 是否创建：以 `Fn::Equals` 比较环境参数（`Ref`）与目标环境值得到条件名，资源声明 `Condition` 指向该条件。引用条件化资源的输出必须声明与资源相同的 `Condition`，否则条件不成立时输出会引用不存在的资源。局部片段（仅示意输出侧写法）：

```json
"DatasourceWorkspaceId": {
  "Condition": "CreateDatasource",
  "Value": {"Fn::GetAtt": ["FeatureDatasource", "WorkspaceId"]}
}
```

其中 `CreateDatasource` 是已声明的条件名，`FeatureDatasource` 是已声明资源的逻辑 ID。条件部署与函数的通用规范见 [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)。

## 容易踩的坑

- 输出与资源用了不同的 `Condition`，或输出漏写 `Condition`，条件不成立的部署会失败。
- 条件化资源在条件成立路径上缺必填属性：条件只控制是否创建，不豁免属性约束。
- `Fn::GetAtt` 使用清单外的属性名，或把参数名当作取属性的资源目标；把仅输出的属性写入 `Properties` 同样不合法。
