# 复用已有网关集群：查询与依赖编排

返回产品入口：[云存储网关](knowledge://clouds/aliyun/products/cloudstoragegateway/cloudstoragegateway.md)。本页覆盖 `DATASOURCE::CloudStorageGateway::StorageBundle` 的使用判断，以及 Gateway 加入已有集群时的依赖编排。

## 何时采用

网关须归属某个网关集群（StorageBundle）。已有集群可复用时，把集群 ID 交给 `ALIYUN::CloudStorageGateway::Gateway` 的 `Properties.StorageBundleId`；需要新建集群时，本页不覆盖集群创建类资源，请查 ROS 资源目录。集群 ID 有两种供给方式：

- **调用方直供**：`"StorageBundleId": {"Ref": "<集群ID参数>"}`。无查询步骤，ID 正确性由调用方保证。
- **同栈查询后引用**：声明数据源查询集群，再让 Gateway 引用其输出，形成「先查询、后创建」的隐式依赖，集群信息可同时用于输出或其他资源。

## Gateway 侧的条件必填规则

- `Properties.StorageBundleId` 在 [Gateway schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cloudstoragegateway-gateway) 中标记可选，但为**条件必填**：未指定 `Properties.ResourceRegionId` 时必须指定 `Properties.StorageBundleId`。
- JSON 可解析不代表满足该约束；复核时逐项检查两个字段至少提供其一。

## 数据源：只读查询已有集群

[官方数据源 schema](https://help.aliyun.com/zh/ros/developer-reference/datasource-cloudstoragegateway-storagebundle)。

- 数据源只读，不创建资源；目标集群须已存在，是否真实存在只能在部署时确认，查不到会导致部署期失败。
- 输入 `Properties.StorageBundleId` **恒必填**（与 Gateway 侧的条件必填不同），由调用方提供已知集群 ID。
- `Properties.RefreshOptions` 可选，取值 `Always`/`Never`：`Never` 表示栈更新时不刷新数据源；`Always` 的完整语义官方摘要截断，启用前查官方文档。
- 输出属性经 `Fn::GetAtt` 读取：`CreateTime`、`Description`、`StorageBundleId`、`StorageBundleName`。输出类型摘要未提供，需要时查官方 schema。
- `StorageBundleId` 既是必填输入也是输出属性：输入写在 `Properties`，输出经 `Fn::GetAtt` 读取，层级不同，输出同名不代表可省略输入。

## 依赖编排（最短局部片段，占位符）

`Resources` 节选，演示数据源声明；逻辑 ID、参数名为占位符，被 `Ref` 引用的参数须在 `Parameters` 中声明：

```json
"<数据源逻辑ID>": {
  "Type": "DATASOURCE::CloudStorageGateway::StorageBundle",
  "Properties": {"StorageBundleId": {"Ref": "<集群ID参数>"}}
}
```

Gateway 侧引用数据源输出：`"StorageBundleId": {"Fn::GetAtt": ["<数据源逻辑ID>", "StorageBundleId"]}`。数据源输出也可用于 `Outputs` 或其他资源属性，属性名必须来自上方官方输出清单。按 `Condition` 启用或跳过数据源时，引用其输出的表达式（含 `Outputs`）应置于相同条件下，避免条件不成立时引用未被查询的资源。

## 易错边界

- 把 Gateway 的 `StorageBundleId` 当纯可选字段省略、又不写 `ResourceRegionId`，离线语法检查发现不了，部署期才会失败。
- 数据源输出属性不属于 `Properties`，不能写进输入；`Fn::GetAtt` 属性名不在官方清单内会引用失败。
- 数据源查询与集群创建是两回事：本数据源不能用来「顺便建集群」。
