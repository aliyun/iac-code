# 读取数据源返回值与按条件创建

返回 [PAI 特征平台主入口](knowledge://clouds/aliyun/products/paifeaturestore/paifeaturestore.md)。

## 何时采用

需要在栈输出中暴露数据源标识、名称或连接信息，同一模板在不同环境下选择性创建数据源，或排查条件化 `ALIYUN::PaiFeatureStore::Datasource` 未创建与部署失败时，按本页处理返回值与条件；数据源在所有环境都必建且无需输出时，只需满足[接入数据源](knowledge://clouds/aliyun/products/paifeaturestore/datasource-onboarding.md)中的属性约束。

## 返回值边界（Fn::GetAtt）

官方可用返回属性：`Config`、`CreateTime`、`DatasourceId`、`DatasourceName`、`Type`、`Uri`、`WorkspaceId`（据[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-paifeaturestore-datasource)）。需求用中文或业务名描述返回字段时，先映射到上述官方属性名再写 `Fn::GetAtt`，不要按字面造属性名，也不要用输入参数名代替返回属性。

- `DatasourceId`、`CreateTime` 仅在创建后生成，只能作输出，不能写入 `Properties`；获取创建后的数据源 ID 用 `DatasourceId`。
- `InstanceId` 只是输入属性，不在返回属性列表内，不能用 `Fn::GetAtt` 获取。
- `Config`、`DatasourceName`、`Type`、`Uri`、`WorkspaceId` 既是输入也是输出属性：输入来自参数或上游，输出经 `Fn::GetAtt` 读取创建后的值，二者不要混淆。
- `Fn::GetAtt` 的属性名必须来自上述列表，第一个元素必须是已声明资源的逻辑 ID；`Ref` 用于引用已声明资源、参数或支持的 ROS 伪参数，两者合法目标集合不同，不能混用。
- 输出 `Config` 可能回显连接配置，含凭据时按需选择输出字段，处理方式见[接入数据源](knowledge://clouds/aliyun/products/paifeaturestore/datasource-onboarding.md)。

获取创建后数据源 ID 的最短片段：`{"Fn::GetAtt": ["<资源逻辑ID>", "DatasourceId"]}`。

## 按环境条件创建

ROS 官方语法允许在 `Resources` 与 `Outputs` 中用 `Condition` 关联条件，条件值为 true 时才创建资源和输出信息（据[Conditions 官方文档](https://help.aliyun.com/zh/ros/user-guide/conditions)与[Outputs 官方文档](https://help.aliyun.com/zh/ros/user-guide/outputs)）。用 `Conditions` 控制 `ALIYUN::PaiFeatureStore::Datasource` 是否创建：以 `Fn::Equals` 比较环境参数（`Ref`）与目标环境值得到条件名，资源声明 `Condition` 指向该条件。引用条件化资源的输出必须声明与资源相同的 `Condition`，否则条件不成立时输出会引用不存在的资源。局部片段（仅示意输出侧写法）：

```json
"DatasourceWorkspaceId": {
  "Condition": "CreateDatasource",
  "Value": {"Fn::GetAtt": ["FeatureDatasource", "WorkspaceId"]}
}
```

其中 `CreateDatasource` 是已声明的条件名，`FeatureDatasource` 是已声明资源的逻辑 ID。条件部署与函数的通用规范见 [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)。

## 条件化数据源缺失或创建失败的排查顺序

多环境模板在栈操作后发现数据源不存在或部署失败时，先按下表归类，再进入对应检查项；归类前不要直接修改 `Uri` 或 `Config`。

| 判定依据 | 归类 | 首要处理 |
| --- | --- | --- |
| 本次栈操作实际参数值使资源 `Condition` 为 false，数据源不存在 | 预期跳过 | 确认业务意图；确需创建时修正参数取值或条件定义后做受控更新 |
| 输出漏写 `Condition`、使用另一个条件名或绑定相反条件 | 引用侧条件不一致 | 修正输出 `Condition`，使其与资源声明一致；不要把资源改成无条件创建来掩盖跳过意图 |
| 资源条件为 true 但创建或更新失败 | 属性约束或更新边界问题 | 按下方约束逐项核对；涉及不可更新字段时规划新建 |

1. **先核对条件实际结果。** 找到资源 `Condition` 指向的原始条件定义，取本次栈操作实际使用的环境参数值，与 `Fn::Equals` 的比较值逐项核对拼写、大小写与取值是否严格一致（`Fn::Equals` 比较两个任意类型的值并返回 true/false，见[官方函数文档](https://help.aliyun.com/zh/ros/user-guide/function-equals)）。比较结果不相等时条件为 false，数据源不创建是模板选择的结果，不是注册失败。
2. **再核对引用侧条件。** 引用该资源的每个输出必须声明与资源相同的 `Condition`；漏写或写错时故障在输出引用侧，先修输出条件，再判断资源是否仍需创建。
3. **条件成立后再核对属性约束。** 此时的失败才属于创建路径问题，按[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-paifeaturestore-datasource)逐项核对：`DatasourceName`、`InstanceId`、`Type`、`Uri`、`WorkspaceId` 五项必填；`DatasourceName` 以字母或数字开头，仅含字母、数字和下划线且不超过 63；`Uri` 不超过 64；`Type` 仅可取 `Hologres`、`GraphCompute`、`FeatureDB`、`MaxCompute`；`Config` 是可选 `Map`，不能用来补必填。字段细节与引擎对应关系见[接入数据源](knowledge://clouds/aliyun/products/paifeaturestore/datasource-onboarding.md)；字段核对仍通过而失败持续时，再查栈事件、部署日志、权限与上游实例、工作空间、引擎的可访问性，不要反复修改 `Uri` 或 `Config`。
4. **更新失败先分清更新边界。** 失败涉及 `InstanceId`、`Type` 或 `WorkspaceId` 变化时，官方属性表标记这三项不允许更新，应按新实例、引擎类型或工作空间规划新建数据源，不能靠改 `Config` 或期望原地改动生效，详见[迁移数据源与规划配置更新](knowledge://clouds/aliyun/products/paifeaturestore/datasource-migration-and-updates.md)。

## 容易踩的坑

- 输出与资源用了不同的 `Condition`，或输出漏写 `Condition`，条件不成立的部署会失败。
- 条件化资源在条件成立路径上缺必填属性：条件只控制是否创建，不豁免属性约束。
- 把条件为假的预期未创建误判为注册失败，直接修改 `Uri` 或 `Config`；二者不改变条件，也不会让资源被创建。
- `Fn::GetAtt` 使用清单外的属性名，或把参数名当作取属性的资源目标；把仅输出的属性写入 `Properties` 同样不合法。
