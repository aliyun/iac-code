# SAE 命名空间配置项：选型与变更条件

本专题属于 [SAE 产品入口](knowledge://clouds/aliyun/products/sae/sae.md)，只承接 `ALIYUN::SAE::ConfigMap` 新建、依赖与输出接线；新建场景到本页为止，已存在配置项的接管、改名、换命名空间与替换保护回入口分流。

## 何时采用

- **选用**：目标命名空间已确定，键值配置需由 ROS 栈创建并持续维护。官方定义该类型用于在命名空间中创建 ConfigMap 实例（[ALIYUN::SAE::ConfigMap 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-sae-configmap)）。
- **不选用**：只做环境隔离、查询或盘点回入口 Namespace 分流，不虚构 `DATASOURCE::SAE::ConfigMap`；承载凭据回入口 Secret 分流，不互相推断加密与适用范围。
- **职责边界**：`ALIYUN::SAE::Namespace` 管理运行环境，不自动创建键值配置；`ALIYUN::SAE::ConfigMap` 不替代命名空间或应用部署。

## 创建前核对

依据 [ALIYUN::SAE::ConfigMap 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-sae-configmap)：

- `Data`（Map，必填）：JSON 键值对象；常见示例 `{"k1":"v1","k2":"v2"}` 不是键名或取值白名单。不要再包一层 `Data`，也不要套用 `ALIYUN::SAE::Secret` 的 `SecretData` 包裹格式。
- `NamespaceId`（String，必填）：实际目标命名空间 ID，不套用命名空间短版 ID 的长度或小写约束。
- `Name`（String，必填）：数字、字母、下划线组合，且以字母开头。
- `Description`（String，可选）：不可输入空格，不超过 255 个字符。

## 依赖与参数接线

- 同栈创建命名空间时，`NamespaceId` 引用 `ALIYUN::SAE::Namespace` 的 `Fn::GetAtt` 输出，先建命名空间、再建配置项；复用已有命名空间时传入实际 ID，或经 `DATASOURCE::SAE::Namespace` 查询后引用。
- `Name`、`NamespaceId` 对应 ROS `String` 参数，`Data` 对应 `Json` 参数；外部输入逐项绑定资源属性，同一输入不重复建参数，参数名与属性名是两个命名域。
- 必填输入由不设置 `Default` 表达；`Required` 仅影响控制台前端展示、不参与参数校验，不要额外写 `Required: true`。`NoEcho` 只遮蔽回显，不是加密或格式校验（[Parameters](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。输入、引用或字段冲突时，回主入口查阅顺序按报错类型处理。

## 输出引用与生效边界

官方 `Fn::GetAtt` 输出只有 `ConfigMapId` 与 `NamespaceId`：前者接线配置项实例，后者确认归属命名空间。最短局部片段：

```json
{"Fn::GetAtt": ["<ConfigMap资源逻辑ID>", "ConfigMapId"]}
```

不要引用 `Name`、`Data`、`Description` 等输入属性，也不要用输入参数、资源自身或命名空间数据源详情替代返回值；`Ref` 返回值未被现有官方摘录覆盖，使用前回主入口字段核对流程。创建或输出成功不代表应用已引用、已挂载或已加载配置；应用引用与生效方式见[管理和使用配置项（K8s ConfigMap）](https://help.aliyun.com/zh/sae/manage-and-use-configuration-items-k8s-configmap)，官方要求修改后手动重新部署引用应用。
