# 绑定 EAIS 实例到 ECS/ECI 客户端（ALIYUN::EAIS::ClientInstanceAttachment）

返回[EAIS 产品入口](knowledge://clouds/aliyun/products/eais/eais.md)。

## 何时采用

创建 EAIS 实例后，须将其绑定到客户端实例（ECS 实例或 ECI 实例），才能为客户端提供 GPU 资源（[AttachEaisEi API](https://help.aliyun.com/zh/eais/developer-reference/api-eais-2019-06-24-attacheaisei)）。EAIS 实例与客户端实例均已存在时，在 ROS 模板中用本资源声明绑定关系；它只建立绑定，不创建 EAIS 实例、客户端或网络资源。EAIS 实例尚不存在时先创建，见[创建 EAIS 实例](knowledge://clouds/aliyun/products/eais/create-eais-instance.md)；只需读取实例信息而不绑定时用 `DATASOURCE::EAIS::Instance`。

## 前提与数量限制

官方绑定操作文档（[绑定一个 EAIS 实例](https://help.aliyun.com/zh/eais/user-guide/bind-an-eais-instance)）核实的前提与限制：

- EAIS 实例状态须为「可绑定」；待绑定的 ECS 实例当前未绑定任意一个 EAIS 实例。
- 一个 EAIS 实例仅支持绑定一个 ECS 实例；一个 ECS 实例可绑定的 EAIS 个数与使用的模型有关：TensorFlow 模型只能绑定 1 个，PyTorch 模型最多可绑定 256 个。
- 绑定对 VPC、交换机与可用区归属的网络匹配要求未被当前已核实资料覆盖，部署前以该绑定文档与 AttachEaisEi 接口说明确认，不要凭推断写入约束。

## 依赖什么

官方定义：[ALIYUN::EAIS::ClientInstanceAttachment](https://help.aliyun.com/zh/ros/developer-reference/aliyun-eais-clientinstanceattachment)。

- `ClientInstanceId`（String，必填，不允许更新）：待绑定的 ECS 或 ECI 客户端实例 ID。
- `InstanceId`（String，必填，不允许更新）：EAIS 实例 ID。
- 两个 ID 均可由调用方通过已声明 String 参数经 `Ref` 提供；绑定同栈新建的 EAIS 实例时，`InstanceId` 可用 `Fn::GetAtt` 引用 `ALIYUN::EAIS::Instance` 的 `InstanceId` 输出，该引用同时表达资源间依赖。客户端实例通常是堆栈外已有实例，由参数提供。
- 官方资源定义仅列出上述两个属性；其他可选属性与其他部署模式的条件必选项未核实，写入前查 ROS `GetResourceType`（`ResourceType=ALIYUN::EAIS::ClientInstanceAttachment`），不得凭输出字段名或 API/SDK 参数推断 ROS 属性层级。

## 输出与条件控制

- 可用输出属性（`Fn::GetAtt`）仅 `ClientInstanceId`、`InstanceId`、`VSwitchId` 三项，与 `ALIYUN::EAIS::Instance` / `DATASOURCE::EAIS::Instance` 的输出列表不同，不得混用；`VSwitchId` 是输出属性，返回交换机 ID，不要当作已核实输入写入 Properties。
- 按环境开关控制是否绑定与是否返回输出时，资源与引用它的输出使用同一条件；条件为真时两个必填属性仍须齐全且取值合法（条件写法见[复用与查询已有实例](knowledge://clouds/aliyun/products/eais/query-existing-eais-instance.md)）。

最短局部片段（两个实例均已存在、ID 由调用方提供；尖括号为占位符，非完整模板，名称与取值以用户指定为准）：

```json
{
  "Resources": {
    "<绑定资源逻辑ID>": {
      "Type": "ALIYUN::EAIS::ClientInstanceAttachment",
      "Properties": {
        "ClientInstanceId": { "Ref": "<客户端实例ID参数名>" },
        "InstanceId": { "Ref": "<EAIS实例ID参数名>" }
      }
    }
  },
  "Outputs": {
    "<输出名>": {
      "Value": { "Fn::GetAtt": ["<绑定资源逻辑ID>", "VSwitchId"] }
    }
  }
}
```

## 易错边界

- 不要把 `ALIYUN::EAIS::Instance` 的创建属性（如 `InstanceType`、`CreateWithNotebook`）移入本资源的 Properties。
- 两个必填属性均不允许更新，调整绑定关系前按官方文档确认变更行为。
- 不要把 `ZoneId`、`JupyterUrl` 等实例输出套用到本资源；对其 `Fn::GetAtt` 的属性名仅限上节三项。
- 实例/数据源上的 `Client*` 输出只反映关联客户端信息，不代表已建立绑定。

来源：[ALIYUN::EAIS::ClientInstanceAttachment 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-eais-clientinstanceattachment)、[AttachEaisEi API](https://help.aliyun.com/zh/eais/developer-reference/api-eais-2019-06-24-attacheaisei)、[绑定一个 EAIS 实例](https://help.aliyun.com/zh/eais/user-guide/bind-an-eais-instance)。
